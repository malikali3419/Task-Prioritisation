import time
from datetime import datetime
from typing import Optional, Dict, Any

from config import (
    MAX_PAID_STREAK, FAIRNESS_THRESHOLD, EMPTY_QUEUE_SLEEP, NO_TASK_SLEEP,
    STATS_LOG_INTERVAL, QUEUE_STATUS_INTERVAL,
    PAID_USER_BONUS, FREE_USER_BONUS, AGING_FACTOR
)
from logger import logger
from task_manager import task_manager
from analytics import analytics


class TaskDispatcher:
    """
    Core task dispatcher that processes tasks based on priority and fairness rules.
    
    The dispatcher continuously monitors the queue, selects tasks based on priority,
    enforces fairness to prevent starvation, and processes tasks while maintaining
    comprehensive logging and statistics.
    """
    
    def __init__(self):
        """Initialize the TaskDispatcher."""
        self.paid_streak = 0
        self.processed_count = 0
        self.start_time = datetime.utcnow()
        self.running = False
    
    def check_fairness_required(self, queue_stats: Dict[str, Any]) -> bool:
        """
        Enhanced fairness check considering queue composition with detailed logging.
        
        Args:
            queue_stats: Current queue statistics
            
        Returns:
            bool: True if fairness enforcement is required
        """
        logger.debug(f"🔍 Fairness check: paid_streak={self.paid_streak}, "
                    f"free_ratio={queue_stats.get('free_ratio', 0):.3f}, "
                    f"free_tasks={queue_stats.get('free', 0)}")
        
        # Force fairness if paid streak limit reached
        if self.paid_streak >= MAX_PAID_STREAK:
            logger.log_fairness_trigger("streak", self.paid_streak)
            return True
        
        # Also consider overall queue fairness
        if queue_stats["total"] > 0:
            free_ratio = queue_stats["free"] / queue_stats["total"]
            if free_ratio >= FAIRNESS_THRESHOLD and queue_stats["free"] > 0:
                # If we have enough free tasks, occasionally prioritize them
                if self.paid_streak >= 2:  # More lenient fairness
                    details = f"free_ratio={free_ratio:.3f} >= {FAIRNESS_THRESHOLD}, paid_streak={self.paid_streak}"
                    logger.log_fairness_trigger("composition", details)
                    return True
        
        return False
    
    def select_next_task(self, queue_stats: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Select the next task to process based on priority and fairness rules.
        
        Args:
            queue_stats: Current queue statistics
            
        Returns:
            Selected task or None if no task available
        """
        # Enhanced fairness check
        force_free = self.check_fairness_required(queue_stats)
        
        if force_free:
            task = task_manager.pop_next_free_task()
            if task:
                self.paid_streak = 0
                logger.log_fairness_enforced(task['id'], queue_stats['paid'], queue_stats['free'])
                return task
            else:
                task = task_manager.pop_highest_priority()
                logger.warning("⚠️  No free tasks available for fairness slot, using highest priority")
                return task
        else:
            return task_manager.pop_highest_priority()
    
    def process_task(self, task: Dict[str, Any], queue_stats: Dict[str, Any]) -> None:
        """
        Process a single task with detailed logging and monitoring.
        
        Args:
            task: Task to process
            queue_stats: Current queue statistics for context
        """
        # Calculate final priority score for logging
        priority_score = task_manager.get_priority_score(task)
        
        # Log detailed task info
        queued_at = datetime.fromisoformat(task["queued_at"])
        wait_time = (datetime.utcnow() - queued_at).total_seconds()
        
        # Special logging for free tasks in paid-heavy queue
        if task['user_type'] == 'free' and queue_stats['free_ratio'] < 0.1:
            logger.log_rare_free_task(task['id'], priority_score, wait_time, queue_stats['free_ratio'])
        else:
            logger.log_task_processing(
                task['id'], task['user_type'], priority_score, 
                task['processing_time'], wait_time, self.paid_streak
            )
        
        # Simulate task processing
        time.sleep(task["processing_time"])
        
        # Update statistics
        analytics.update_stats(task["user_type"])
        self.processed_count += 1
        
        # Update paid streak
        if task["user_type"] == "paid":
            self.paid_streak += 1
        else:
            self.paid_streak = 0
    
    def log_periodic_updates(self, queue_stats: Dict[str, Any]) -> None:
        """
        Log periodic status updates and analytics.
        
        Args:
            queue_stats: Current queue statistics
        """
        # Log queue status every N tasks or when free ratio is low
        if (self.processed_count % QUEUE_STATUS_INTERVAL == 0 or 
            (queue_stats["free_ratio"] < 0.1 and queue_stats["free"] > 0)):
            logger.log_queue_status(
                queue_stats['total'], queue_stats['paid'], 
                queue_stats['free'], queue_stats['free_ratio']
            )
            
            # Show detailed analytics for large queues
            if analytics.should_log_detailed_analytics(queue_stats):
                analytics.log_detailed_analytics()
        
        # Enhanced periodic stats logging
        if self.processed_count % STATS_LOG_INTERVAL == 0:
            processing_stats = analytics.get_processing_stats()
            performance = analytics.get_performance_metrics(self.start_time, self.processed_count)
            
            logger.log_progress_report(
                processing_stats["total"], processing_stats["paid"], 
                processing_stats["free"], performance["processing_rate"], 
                self.paid_streak
            )
    
    def run(self) -> None:
        """
        Main dispatcher loop that continuously processes tasks.
        
        This is the core method that runs the task processing system.
        It monitors the queue, selects tasks, processes them, and maintains
        all logging and statistics.
        """
        logger.log_startup(PAID_USER_BONUS, FREE_USER_BONUS, AGING_FACTOR, MAX_PAID_STREAK)
        
        self.running = True
        self.start_time = datetime.utcnow()
        
        while self.running:
            try:
                queue_stats = analytics.get_queue_stats()
                
                if queue_stats["total"] == 0:
                    logger.info("📭 Queue empty, waiting for tasks...")
                    time.sleep(EMPTY_QUEUE_SLEEP)
                    continue
                
                # Log periodic updates
                self.log_periodic_updates(queue_stats)
                
                # Select and process next task
                task = self.select_next_task(queue_stats)
                
                if not task:
                    time.sleep(NO_TASK_SLEEP)
                    continue
                
                # Process the selected task
                self.process_task(task, queue_stats)
                
            except KeyboardInterrupt:
                logger.log_system_shutdown("user")
                self.running = False
                break
            except Exception as e:
                logger.error(f"❌ Error in dispatcher loop: {e}")
                time.sleep(1)
    
    def stop(self) -> None:
        """Stop the dispatcher gracefully."""
        logger.info("🛑 Stopping dispatcher...")
        self.running = False
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current dispatcher status and statistics.
        
        Returns:
            Status dictionary with current state information
        """
        runtime = (datetime.utcnow() - self.start_time).total_seconds()
        queue_stats = analytics.get_queue_stats()
        processing_stats = analytics.get_processing_stats()
        
        return {
            "running": self.running,
            "processed_count": self.processed_count,
            "paid_streak": self.paid_streak,
            "runtime_seconds": round(runtime, 2),
            "processing_rate": round(self.processed_count / runtime, 2) if runtime > 0 else 0,
            "queue_stats": queue_stats,
            "processing_stats": processing_stats
        }
    
    def reset_stats(self) -> None:
        """Reset dispatcher statistics."""
        self.paid_streak = 0
        self.processed_count = 0
        self.start_time = datetime.utcnow()
        analytics.clear_stats()
        logger.info("📊 Dispatcher statistics reset")


dispatcher = TaskDispatcher()
