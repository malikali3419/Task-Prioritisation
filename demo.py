import time
import random
import threading

from config import (
    RUNTIME_TASK_COUNT, RUNTIME_TASK_DELAY_RANGE, RUNTIME_TASK_PROC_RANGE
)
from logger import logger
from task_manager import task_manager
from analytics import analytics


class DemoManager:
    """
    Manages demonstration scenario for the task prioritization system.
    """
    
    def __init__(self):
        """Initialize the DemoManager."""
        pass

    @staticmethod
    def clear_all_data() -> None:
        """Clear all existing queue and statistics data."""
        logger.info("🧹 Clearing existing queue and stats...")
        task_manager.clear_queue()
        analytics.clear_stats()
    
    def run_regular_demo(self) -> None:
        """Run a regular demo with mixed tasks to show normal prioritization."""
        print("🚀 Starting Enhanced Task Prioritization Demo")
        print("=" * 50)
        
        # Clear existing data
        self.clear_all_data()
        
        # Add diverse test tasks to demonstrate prioritization
        test_tasks = [
            ("paid", 2.0),    # Medium paid task
            ("free", 1.0),    # Short free task  
            ("paid", 5.0),    # Long paid task
            ("paid", 0.5),    # Very short paid task
            ("free", 3.0),    # Medium free task
            ("paid", 1.5),    # Short paid task
            ("free", 0.3),    # Very short free task
            ("paid", 4.0),    # Long paid task
            ("free", 2.0),    # Medium free task
            ("paid", 0.8),    # Short paid task
        ]
        
        print(f"Adding {len(test_tasks)} test tasks...")
        for user_type, proc_time in test_tasks:
            task_manager.add_task(user_type, proc_time)
            time.sleep(0.1)  # Small delay to create different queue times
        
        self._show_demo_analysis()

    @staticmethod
    def _show_demo_analysis() -> None:
        """Show analysis of the demo queue."""
        stats = analytics.get_queue_stats()
        
        print("\\n📊 Initial Queue Status:")
        print(f"Total tasks: {stats['total']}")
        print(f"Paid tasks: {stats['paid']}")
        print(f"Free tasks: {stats['free']}")
        print(f"Average wait time: {stats['avg_wait']:.1f}s")
        
        print("\\n🎯 Priority Scores for all tasks:")
        top_tasks = analytics.get_top_priority_tasks(stats['total'])
        
        for task_info in top_tasks:
            task = task_info["task"]
            score = task_info["score"]
            print(f"  {task['user_type'].upper()} task {task['id']} - Score: {score:.2f} "
                  f"(proc_time: {task['processing_time']}s)")
        
        print("\\n🔄 Starting task processing...")
        print("=" * 50)

    @staticmethod
    def add_runtime_tasks() -> None:
        """Add tasks during runtime to test dynamic prioritization."""
        def task_generator():
            time.sleep(5)  # Wait 5 seconds before adding tasks
            for i in range(RUNTIME_TASK_COUNT):
                user_type = random.choice(["paid", "free"])
                proc_time = random.uniform(*RUNTIME_TASK_PROC_RANGE)
                task_manager.add_task(user_type, proc_time)
                logger.info(f"🆕 Runtime task added: {user_type} ({proc_time:.1f}s)")
                time.sleep(random.uniform(*RUNTIME_TASK_DELAY_RANGE))
        
        thread = threading.Thread(target=task_generator, daemon=True)
        thread.start()
        logger.info("🔄 Runtime task generator started")


demo_manager = DemoManager()
