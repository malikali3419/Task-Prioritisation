import redis
from datetime import datetime
from typing import Dict, List, Any, Optional

from config import (
    REDIS_HOST, REDIS_PORT, REDIS_DB, REDIS_STATS_KEY,
    HIGH_RISK_FREE_RATIO, LOW_RISK_FREE_RATIO, LARGE_QUEUE_THRESHOLD,
    MILESTONE_INTERVAL
)
from logger import logger
from task_manager import task_manager


class Analytics:
    """
    Analytics and monitoring system for task processing.
    
    Provides real-time statistics, fairness monitoring, and performance metrics.
    """
    
    def __init__(self):
        """Initialize Analytics with Redis connection."""
        try:
            self.redis = redis.StrictRedis(
                host=REDIS_HOST, 
                port=REDIS_PORT, 
                db=REDIS_DB, 
                decode_responses=True
            )
            logger.debug("✅ Analytics Redis connection established")
        except Exception as e:
            logger.error(f"❌ Failed to connect Analytics to Redis: {e}")
            raise
    
    def update_stats(self, task_type: str) -> None:
        """
        Update processing statistics for completed tasks.
        
        Args:
            task_type: "paid" or "free"
        """
        try:
            stats_key = f"{REDIS_STATS_KEY}:{task_type}"
            new_count = self.redis.incr(stats_key)
            total_count = self.redis.incr(f"{REDIS_STATS_KEY}:total")
            
            logger.debug(f"📊 Stats updated: {task_type}={new_count}, total={total_count}")
            
            if total_count % MILESTONE_INTERVAL == 0:
                paid_count = int(self.redis.get(f"{REDIS_STATS_KEY}:paid") or 0)
                free_count = int(self.redis.get(f"{REDIS_STATS_KEY}:free") or 0)
                logger.log_milestone(total_count, paid_count, free_count)
                       
        except Exception as e:
            logger.error(f"❌ Error updating stats: {e}")
    
    def get_processing_stats(self) -> Dict[str, int]:
        """
        Get current processing statistics.
        
        Returns:
            Dict with total, paid, and free task counts
        """
        try:
            total = int(self.redis.get(f"{REDIS_STATS_KEY}:total") or 0)
            paid = int(self.redis.get(f"{REDIS_STATS_KEY}:paid") or 0)
            free = int(self.redis.get(f"{REDIS_STATS_KEY}:free") or 0)
            
            return {
                "total": total,
                "paid": paid,
                "free": free,
                "paid_ratio": paid / total if total > 0 else 0,
                "free_ratio": free / total if total > 0 else 0
            }
        except Exception as e:
            logger.error(f"❌ Error getting processing stats: {e}")
            return {"total": 0, "paid": 0, "free": 0, "paid_ratio": 0, "free_ratio": 0}

    @staticmethod
    def get_queue_stats() -> Dict[str, Any]:
        """
        Get comprehensive current queue statistics.
        
        Returns:
            Dict with queue composition and timing information
        """
        try:
            tasks = task_manager.get_all_tasks()
            total_tasks = len(tasks)
            
            if total_tasks == 0:
                return {
                    "total": 0, "paid": 0, "free": 0, 
                    "avg_wait": 0, "free_ratio": 0,
                    "max_wait": 0, "min_wait": 0
                }
            
            paid_count = sum(1 for t in tasks if t["user_type"] == "paid")
            free_count = total_tasks - paid_count
            
            # Calculate wait time statistics
            now = datetime.utcnow()
            wait_times = []
            for task in tasks:
                try:
                    queued_at = datetime.fromisoformat(task["queued_at"])
                    wait_time = (now - queued_at).total_seconds()
                    wait_times.append(wait_time)
                except Exception:
                    continue
            
            avg_wait = sum(wait_times) / len(wait_times) if wait_times else 0
            max_wait = max(wait_times) if wait_times else 0
            min_wait = min(wait_times) if wait_times else 0
            
            stats = {
                "total": total_tasks,
                "paid": paid_count,
                "free": free_count,
                "avg_wait": round(avg_wait, 2),
                "max_wait": round(max_wait, 2),
                "min_wait": round(min_wait, 2),
                "free_ratio": round(free_count / total_tasks, 3) if total_tasks > 0 else 0
            }
            
            logger.debug(f"📊 Queue stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"❌ Error getting queue stats: {e}")
            return {
                "total": 0, "paid": 0, "free": 0, 
                "avg_wait": 0, "free_ratio": 0,
                "max_wait": 0, "min_wait": 0
            }

    @staticmethod
    def get_detailed_analytics() -> Optional[Dict[str, Any]]:
        """
        Generate comprehensive analytics about the current queue state.
        
        Returns:
            Detailed analytics dictionary or None if queue is empty
        """
        try:
            tasks = task_manager.get_all_tasks()
            if not tasks:
                return None
            
            # Separate tasks by type
            paid_tasks = [t for t in tasks if t["user_type"] == "paid"]
            free_tasks = [t for t in tasks if t["user_type"] == "free"]
            
            now = datetime.utcnow()
            
            # Calculate wait time analytics
            def get_wait_times(task_list):
                wait_times = []
                for task in task_list:
                    try:
                        queued_at = datetime.fromisoformat(task["queued_at"])
                        wait_time = (now - queued_at).total_seconds()
                        wait_times.append(wait_time)
                    except Exception:
                        continue
                return wait_times
            
            paid_wait_times = get_wait_times(paid_tasks)
            free_wait_times = get_wait_times(free_tasks)
            
            # Calculate processing time analytics
            paid_proc_times = [t["processing_time"] for t in paid_tasks]
            free_proc_times = [t["processing_time"] for t in free_tasks]
            
            # Calculate priority score analytics
            paid_scores = [task_manager.get_priority_score(t) for t in paid_tasks]
            free_scores = [task_manager.get_priority_score(t) for t in free_tasks]
            
            def safe_stats(values):
                if not values:
                    return {"avg": 0, "max": 0, "min": 0, "count": 0}
                return {
                    "avg": round(sum(values) / len(values), 2),
                    "max": round(max(values), 2),
                    "min": round(min(values), 2),
                    "count": len(values)
                }
            
            analytics = {
                "queue_composition": {
                    "total": len(tasks),
                    "paid": len(paid_tasks),
                    "free": len(free_tasks),
                    "free_ratio": len(free_tasks) / len(tasks)
                },
                "wait_times": {
                    "paid": safe_stats(paid_wait_times),
                    "free": safe_stats(free_wait_times)
                },
                "processing_times": {
                    "paid": safe_stats(paid_proc_times),
                    "free": safe_stats(free_proc_times)
                },
                "priority_scores": {
                    "paid": safe_stats(paid_scores),
                    "free": safe_stats(free_scores)
                }
            }
            
            return analytics
            
        except Exception as e:
            logger.error(f"❌ Error in detailed analytics: {e}")
            return None
    
    def log_detailed_analytics(self) -> None:
        """Log comprehensive analytics about the current queue state."""
        analytics = self.get_detailed_analytics()
        if not analytics:
            return
        
        comp = analytics["queue_composition"]
        wait = analytics["wait_times"]
        scores = analytics["priority_scores"]
        
        logger.info("📊 DETAILED QUEUE ANALYTICS:")
        logger.info(f"   📈 Queue Composition: {comp['paid']} paid, {comp['free']} free")
        
        if wait["paid"]["count"] > 0:
            p_wait = wait["paid"]
            logger.info(f"   ⏱️  Paid Wait Times: avg={p_wait['avg']:.1f}s, "
                       f"max={p_wait['max']:.1f}s, min={p_wait['min']:.1f}s")
        
        if wait["free"]["count"] > 0:
            f_wait = wait["free"]
            logger.info(f"   ⏱️  Free Wait Times: avg={f_wait['avg']:.1f}s, "
                       f"max={f_wait['max']:.1f}s, min={f_wait['min']:.1f}s")
        
        if scores["paid"]["count"] > 0:
            p_scores = scores["paid"]
            logger.info(f"   🎯 Paid Priority Scores: avg={p_scores['avg']:.1f}, "
                       f"max={p_scores['max']:.1f}, min={p_scores['min']:.1f}")
        
        if scores["free"]["count"] > 0:
            f_scores = scores["free"]
            logger.info(f"   🎯 Free Priority Scores: avg={f_scores['avg']:.1f}, "
                       f"max={f_scores['max']:.1f}, min={f_scores['min']:.1f}")
        
        # Fairness risk assessment
        self.assess_fairness_risk(comp["free_ratio"], comp["free"])

    @staticmethod
    def assess_fairness_risk(free_ratio: float, free_count: int) -> str:
        """
        Assess and log fairness risk based on queue composition.
        
        Args:
            free_ratio: Ratio of free tasks to total tasks
            free_count: Number of free tasks in queue
            
        Returns:
            Risk level: "high", "medium", "low", or "none"
        """
        if free_count == 0:
            logger.warning("⚠️  FAIRNESS RISK: No free tasks in queue!")
            return "high"
        elif free_ratio < HIGH_RISK_FREE_RATIO:
            logger.warning(f"⚠️  FAIRNESS RISK: Only {free_ratio:.1%} free tasks in queue!")
            return "high"
        elif free_ratio < LOW_RISK_FREE_RATIO:
            logger.info(f"⚖️  Fairness concern: {free_ratio:.1%} free tasks (low)")
            return "medium"
        else:
            return "low"

    @staticmethod
    def get_performance_metrics(start_time: datetime, processed_count: int) -> Dict[str, float]:
        """
        Calculate performance metrics.
        
        Args:
            start_time: When processing started
            processed_count: Number of tasks processed
            
        Returns:
            Performance metrics dictionary
        """
        try:
            elapsed = (datetime.utcnow() - start_time).total_seconds()
            rate = processed_count / elapsed if elapsed > 0 else 0
            
            return {
                "elapsed_time": round(elapsed, 2),
                "processing_rate": round(rate, 2),
                "avg_time_per_task": round(elapsed / processed_count, 2) if processed_count > 0 else 0
            }
        except Exception as e:
            logger.error(f"❌ Error calculating performance metrics: {e}")
            return {"elapsed_time": 0, "processing_rate": 0, "avg_time_per_task": 0}
    
    def clear_stats(self) -> bool:
        """
        Clear all processing statistics.
        
        Returns:
            bool: True if successful
        """
        try:
            self.redis.delete(f"{REDIS_STATS_KEY}:paid")
            self.redis.delete(f"{REDIS_STATS_KEY}:free") 
            self.redis.delete(f"{REDIS_STATS_KEY}:total")
            logger.info("🧹 Processing statistics cleared")
            return True
        except Exception as e:
            logger.error(f"❌ Error clearing stats: {e}")
            return False

    @staticmethod
    def should_log_detailed_analytics(queue_stats: Dict[str, Any]) -> bool:
        """
        Determine if detailed analytics should be logged based on queue state.
        
        Args:
            queue_stats: Current queue statistics
            
        Returns:
            bool: True if detailed analytics should be logged
        """
        return queue_stats["total"] > LARGE_QUEUE_THRESHOLD

    @staticmethod
    def get_top_priority_tasks(limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get the top priority tasks without removing them from queue.
        
        Args:
            limit: Maximum number of tasks to return
            
        Returns:
            List of top priority tasks with their scores
        """
        try:
            tasks = task_manager.get_all_tasks()
            if not tasks:
                return []
            
            # Calculate scores and sort
            task_scores = []
            for task in tasks:
                score = task_manager.get_priority_score(task)
                task_scores.append({
                    "task": task,
                    "score": score
                })
            
            task_scores.sort(key=lambda x: x["score"], reverse=True)
            return task_scores[:limit]
            
        except Exception as e:
            logger.error(f"❌ Error getting top priority tasks: {e}")
            return []


analytics = Analytics()
