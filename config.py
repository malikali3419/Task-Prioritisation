"""
Configuration settings for the Task Prioritization System.

This module contains all configurable parameters for the task dispatcher,
including Redis connection settings, priority weights, and performance tuning.
"""

REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0
REDIS_TASKS_KEY = "task_queue"
REDIS_STATS_KEY = "task_stats"

# Base priority for paid users
PAID_USER_BONUS = 100      

FREE_USER_BONUS = 10

SHORT_TASK_MULTIPLIER = 50 # Bonus multiplier for shorter tasks (higher = more bonus)
AGING_FACTOR = 3           # Points added per minute waiting in queue

# After N consecutive paid tasks, force a free task
MAX_PAID_STREAK = 5        # After N consecutive paid tasks, force a free task
FAIRNESS_THRESHOLD = 0.3   # 30% minimum free task ratio for enhanced fairness

STATS_LOG_INTERVAL = 25    # Log progress every N tasks
QUEUE_STATUS_INTERVAL = 50 # Log queue status every N tasks
MILESTONE_INTERVAL = 100   # Log milestone every N tasks

EMPTY_QUEUE_SLEEP = 1.0    # Sleep time when queue is empty
NO_TASK_SLEEP = 0.5        # Sleep time when no task is available

HIGH_RISK_FREE_RATIO = 0.05  # Trigger high risk warning if < 5% free tasks
LOW_RISK_FREE_RATIO = 0.10   # Trigger low risk warning if < 10% free tasks

LARGE_QUEUE_THRESHOLD = 100  # Enable detailed analytics for queues > this size

DEMO_SHORT_TASK_PERCENT = 80
DEMO_MEDIUM_TASK_PERCENT = 15
# Long task percent = 100 - short - medium

RUNTIME_TASK_COUNT = 5           # Number of tasks to add during runtime
RUNTIME_TASK_DELAY_RANGE = (2, 4)  # Delay range between runtime tasks
RUNTIME_TASK_PROC_RANGE = (0.5, 3.0)  # Processing time range for runtime tasks

def validate_config():
    """Validate configuration settings for consistency."""
    errors = []
    
    if not isinstance(REDIS_PORT, int) or REDIS_PORT <= 0:
        errors.append("REDIS_PORT must be a positive integer")
    
    if PAID_USER_BONUS <= FREE_USER_BONUS:
        errors.append("PAID_USER_BONUS should be greater than FREE_USER_BONUS")
    
    if SHORT_TASK_MULTIPLIER <= 0:
        errors.append("SHORT_TASK_MULTIPLIER must be positive")
    
    if AGING_FACTOR < 0:
        errors.append("AGING_FACTOR must be non-negative")
    
    if MAX_PAID_STREAK <= 0:
        errors.append("MAX_PAID_STREAK must be positive")
    
    if not 0 <= FAIRNESS_THRESHOLD <= 1:
        errors.append("FAIRNESS_THRESHOLD must be between 0 and 1")
    
    if DEMO_SHORT_TASK_PERCENT + DEMO_MEDIUM_TASK_PERCENT >= 100:
        errors.append("DEMO_SHORT_TASK_PERCENT + DEMO_MEDIUM_TASK_PERCENT must be < 100")
    
    if errors:
        raise ValueError(f"Configuration validation errors: {'; '.join(errors)}")
    
    return True


validate_config()
