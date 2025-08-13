import redis
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Any

from config import (
    REDIS_HOST, REDIS_PORT, REDIS_DB, REDIS_TASKS_KEY,
    PAID_USER_BONUS, FREE_USER_BONUS, SHORT_TASK_MULTIPLIER, AGING_FACTOR
)
from logger import logger


class TaskManager:
    """
    Manages task operations including creation, priority calculation, and queue management.
    """
    
    def __init__(self):
        """Initialize TaskManager with Redis connection."""
        try:
            self.redis = redis.StrictRedis(
                host=REDIS_HOST, 
                port=REDIS_PORT, 
                db=REDIS_DB, 
                decode_responses=True
            )

            self.redis.ping()
            logger.debug("✅ Redis connection established")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Redis: {e}")
            raise
    
    def add_task(self, user_type: str, processing_time: float, task_id: str = None) -> str:
        """
        Add a task to the Redis queue.
        
        Args:
            user_type: "paid" or "free"
            processing_time: Time in seconds to process the task
            task_id: Optional custom task ID, auto-generated if None
            
        Returns:
            str: The task ID
            
        Raises:
            ValueError: If user_type is invalid
            Exception: If Redis operation fails
        """
        if user_type not in ["paid", "free"]:
            raise ValueError(f"Invalid user_type: {user_type}. Must be 'paid' or 'free'")
        
        if processing_time <= 0:
            raise ValueError(f"Processing time must be positive, got: {processing_time}")
        
        if task_id is None:
            task_id = f"{int(time.time()*1000)}-{user_type}"
        
        task = {
            "id": task_id,
            "user_type": user_type,
            "processing_time": processing_time,
            "queued_at": datetime.utcnow().isoformat()
        }
        
        try:
            self.redis.rpush(REDIS_TASKS_KEY, json.dumps(task))
            logger.log_task_added(task_id, user_type, processing_time)
            logger.debug(f"Full task data: {task}")
            return task_id
        except Exception as e:
            logger.error(f"❌ Failed to add task {task_id}: {e}")
            raise

    @staticmethod
    def get_priority_score(task: Dict[str, Any]) -> float:
        """
        Calculate enhanced priority score based on user type, processing time, and wait time.
        
        Args:
            task: Task dictionary containing task information
            
        Returns:
            float: Priority score (higher = higher priority)
        """
        try:
            queued_at = datetime.fromisoformat(task["queued_at"])
            wait_minutes = (datetime.utcnow() - queued_at).total_seconds() / 60
            
            if task["user_type"] == "paid":
                base_score = PAID_USER_BONUS
            else:
                base_score = FREE_USER_BONUS
            
            # Short task bonus (inverse relationship with processing time)
            # Shorter tasks get higher priority
            processing_time = max(task["processing_time"], 0.1)  # Avoid division by zero
            short_task_bonus = SHORT_TASK_MULTIPLIER / processing_time
            
            # Aging bonus (increases priority over time)
            aging_bonus = wait_minutes * AGING_FACTOR
            
            # Total priority score
            total_score = base_score + short_task_bonus + aging_bonus
            
            logger.debug(f"Priority calculation for {task.get('id', 'unknown')}: "
                        f"base={base_score}, short_bonus={short_task_bonus:.2f}, "
                        f"aging_bonus={aging_bonus:.2f}, total={total_score:.2f}")
            
            return round(total_score, 2)
            
        except Exception as e:
            logger.error(f"❌ Error calculating priority score for task {task.get('id', 'unknown')}: {e}")
            return 0
    
    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """
        Get all tasks from the Redis queue.
        
        Returns:
            List[Dict]: List of task dictionaries
        """
        try:
            task_data = self.redis.lrange(REDIS_TASKS_KEY, 0, -1)
            tasks = [json.loads(t) for t in task_data]
            logger.debug(f"Retrieved {len(tasks)} tasks from queue")
            return tasks
        except Exception as e:
            logger.error(f"❌ Error retrieving tasks: {e}")
            return []
    
    def pop_highest_priority(self) -> Optional[Dict[str, Any]]:
        """
        Fetch and remove the highest priority task from Redis.
        
        Returns:
            Optional[Dict]: The highest priority task, or None if queue is empty
        """
        tasks = self.get_all_tasks()
        if not tasks:
            return None
        
        try:
            tasks.sort(key=self.get_priority_score, reverse=True)
            
            selected = tasks[0]
            self.redis.lrem(REDIS_TASKS_KEY, 1, json.dumps(selected))
            
            logger.debug(f"Selected highest priority task: {selected['id']} "
                        f"(score: {self.get_priority_score(selected):.2f})")
            
            return selected
            
        except Exception as e:
            logger.error(f"❌ Error popping highest priority task: {e}")
            return None
    
    def pop_next_free_task(self) -> Optional[Dict[str, Any]]:
        """
        Get the next free-tier task (highest priority among free tasks).
        
        Returns:
            Optional[Dict]: The highest priority free task, or None if no free tasks
        """
        tasks = self.get_all_tasks()
        free_tasks = [t for t in tasks if t["user_type"] == "free"]
        
        if not free_tasks:
            logger.debug("No free tasks available")
            return None
        
        try:
            free_tasks.sort(key=self.get_priority_score, reverse=True)
            selected = free_tasks[0]
            
            self.redis.lrem(REDIS_TASKS_KEY, 1, json.dumps(selected))
            
            logger.debug(f"Selected highest priority free task: {selected['id']} "
                        f"(score: {self.get_priority_score(selected):.2f})")
            
            return selected
            
        except Exception as e:
            logger.error(f"❌ Error popping free task: {e}")
            return None
    
    def get_queue_length(self) -> int:
        """
        Get the current length of the task queue.
        
        Returns:
            int: Number of tasks in queue
        """
        try:
            return self.redis.llen(REDIS_TASKS_KEY)
        except Exception as e:
            logger.error(f"❌ Error getting queue length: {e}")
            return 0
    
    def clear_queue(self) -> bool:
        """
        Clear all tasks from the queue.
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.redis.delete(REDIS_TASKS_KEY)
            logger.info("🧹 Task queue cleared")
            return True
        except Exception as e:
            logger.error(f"❌ Error clearing queue: {e}")
            return False
    
    def get_task_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Find a task by its ID in the queue.
        
        Args:
            task_id: The task ID to search for
            
        Returns:
            Optional[Dict]: The task if found, None otherwise
        """
        tasks = self.get_all_tasks()
        for task in tasks:
            if task.get("id") == task_id:
                return task
        return None
    
    def remove_task_by_id(self, task_id: str) -> bool:
        """
        Remove a specific task from the queue by ID.
        
        Args:
            task_id: The task ID to remove
            
        Returns:
            bool: True if task was found and removed, False otherwise
        """
        task = self.get_task_by_id(task_id)
        if not task:
            logger.warning(f"Task {task_id} not found in queue")
            return False
        
        try:
            removed_count = self.redis.lrem(REDIS_TASKS_KEY, 1, json.dumps(task))
            if removed_count > 0:
                logger.info(f"✅ Removed task {task_id} from queue")
                return True
            else:
                logger.warning(f"Failed to remove task {task_id} from queue")
                return False
        except Exception as e:
            logger.error(f"❌ Error removing task {task_id}: {e}")
            return False
    
    def bulk_add_tasks(self, tasks: List[tuple]) -> List[str]:
        """
        Add multiple tasks to the queue efficiently.
        
        Args:
            tasks: List of (user_type, processing_time) tuples
            
        Returns:
            List[str]: List of created task IDs
        """
        task_ids = []
        
        try:
            for user_type, processing_time in tasks:
                task_id = self.add_task(user_type, processing_time)
                task_ids.append(task_id)
            
            logger.info(f"✅ Bulk added {len(task_ids)} tasks to queue")
            return task_ids
            
        except Exception as e:
            logger.error(f"❌ Error in bulk add tasks: {e}")
            return task_ids


task_manager = TaskManager()
