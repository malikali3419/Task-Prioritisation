import logging
import os



class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors for console output and task-specific formatting."""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    TASK_COLORS = {
        'PAID': '\033[94m',     # Blue for paid tasks
        'FREE': '\033[92m',     # Light green for free tasks
    }
    
    def format(self, record):
        """Format log record with appropriate colors based on level and task type."""
        if hasattr(record, 'task_type'):
            color = self.TASK_COLORS.get(record.task_type, self.COLORS.get(record.levelname, ''))
        else:
            color = self.COLORS.get(record.levelname, '')
        
        formatted = super().format(record)
        return f"{color}{formatted}{self.COLORS['RESET']}"


class TaskLogger:
    """
    Centralized logger for the task prioritization system.
    
    Provides methods for different types of logging with appropriate formatting
    and context information.
    """
    
    def __init__(self, name="TaskDispatcher", log_file="task_dispatcher.log"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        self.logger.handlers.clear()
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(funcName)-20s | %(message)s"
        )
        file_handler.setFormatter(file_formatter)
        
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = ColoredFormatter(
            "%(asctime)s | %(levelname)-8s | %(message)s"
        )
        console_handler.setFormatter(console_formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        logging.basicConfig(level=logging.CRITICAL)
    
    def info(self, message, task_type=None):
        """Log info message with optional task type context."""
        extra = {'task_type': task_type} if task_type else {}
        self.logger.info(message, extra=extra)
    
    def debug(self, message, task_type=None):
        """Log debug message with optional task type context."""
        extra = {'task_type': task_type} if task_type else {}
        self.logger.debug(message, extra=extra)
    
    def warning(self, message, task_type=None):
        """Log warning message with optional task type context."""
        extra = {'task_type': task_type} if task_type else {}
        self.logger.warning(message, extra=extra)
    
    def error(self, message, task_type=None):
        """Log error message with optional task type context."""
        extra = {'task_type': task_type} if task_type else {}
        self.logger.error(message, extra=extra)
    
    def critical(self, message, task_type=None):
        """Log critical message with optional task type context."""
        extra = {'task_type': task_type} if task_type else {}
        self.logger.critical(message, extra=extra)
    
    def log_task_added(self, task_id, user_type, processing_time):
        """Log task addition with specific formatting."""
        self.info(f"✅ Task added: {task_id} | Type: {user_type.upper()} | "
                 f"Processing: {processing_time}s", task_type=user_type.upper())
    
    def log_task_processing(self, task_id, user_type, priority_score, processing_time, wait_time, paid_streak):
        """Log task processing with detailed information."""
        if user_type == 'free':
            self.info(f"🔄 Processing {user_type.upper()} task {task_id} | "
                     f"Priority: {priority_score} | Processing: {processing_time}s | "
                     f"Waited: {wait_time:.1f}s | Paid streak: {paid_streak}", 
                     task_type=user_type.upper())
        else:
            self.info(f"🔄 Processing {user_type.upper()} task {task_id} | "
                     f"Priority: {priority_score} | Processing: {processing_time}s | "
                     f"Waited: {wait_time:.1f}s | Paid streak: {paid_streak}", 
                     task_type=user_type.upper())
    
    def log_rare_free_task(self, task_id, priority_score, wait_time, free_ratio):
        """Log processing of rare free task in paid-heavy queue."""
        self.warning(f"🎯 RARE FREE TASK PROCESSING: {task_id} | "
                    f"Priority: {priority_score} | Wait: {wait_time:.1f}s | "
                    f"Free ratio: {free_ratio:.1%}", task_type='FREE')
    
    def log_fairness_enforced(self, task_id, paid_count, free_count):
        """Log fairness enforcement action."""
        self.warning(f"⚖️  FAIRNESS ENFORCED: Selected FREE task {task_id} "
                    f"(queue: {paid_count} paid, {free_count} free)", task_type='FREE')
    
    def log_fairness_trigger(self, trigger_type, details=""):
        """Log fairness trigger with specific reason."""
        if trigger_type == "streak":
            self.warning(f"⚖️  FAIRNESS TRIGGER: Paid streak limit reached ({details})")
        elif trigger_type == "composition":
            self.info(f"⚖️  FAIRNESS TRIGGER: Queue composition fairness ({details})")
    
    def log_milestone(self, total_processed, paid_processed, free_processed):
        """Log processing milestone."""
        self.info(f"🎯 MILESTONE: {total_processed} tasks processed! "
                 f"(Paid: {paid_processed}, Free: {free_processed})")
    
    def log_progress_report(self, total_processed, paid_processed, free_processed, rate, current_streak):
        """Log detailed progress report."""
        paid_percent = paid_processed/total_processed if total_processed > 0 else 0
        free_percent = free_processed/total_processed if total_processed > 0 else 0
        
        self.info(f"📈 PROGRESS REPORT: {total_processed} tasks processed | "
                 f"Paid: {paid_processed} ({paid_percent:.1%}) | "
                 f"Free: {free_processed} ({free_percent:.1%}) | "
                 f"Rate: {rate:.2f} tasks/sec | "
                 f"Current streak: {current_streak}")
    
    def log_queue_status(self, total, paid, free, free_ratio):
        """Log current queue status."""
        self.info(f"📊 Queue Status: {total} total "
                 f"({paid} paid, {free} free, ratio: {free_ratio:.1%})")
    
    def log_startup(self, paid_bonus, free_bonus, aging_factor, max_paid_streak):
        """Log system startup with configuration."""
        self.info("🚀 Enhanced Task Dispatcher started with advanced logging!")
        self.info(f"⚙️  Configuration: PAID_BONUS={paid_bonus}, FREE_BONUS={free_bonus}, "
                 f"AGING_FACTOR={aging_factor}, MAX_PAID_STREAK={max_paid_streak}")
    
    def log_demo_start(self, demo_type):
        """Log demo startup."""
        if demo_type == "stress":
            self.info("🚨 Starting STRESS TEST: 1000 Paid vs 1 Free Task")
        elif demo_type == "regular":
            self.info("🚀 Starting Regular Demo")
        else:
            self.info(f"🎮 Starting {demo_type} Demo")
    
    def log_system_shutdown(self, reason="user"):
        """Log system shutdown."""
        if reason == "user":
            self.info("⏹️  Dispatcher stopped by user")
        elif reason == "error":
            self.error("❌ Dispatcher stopped due to error")
        else:
            self.info(f"⏹️  Dispatcher stopped: {reason}")


# Global logger instance
logger = TaskLogger()

# Convenience functions for backward compatibility
def info(message, task_type=None):
    """Log info message."""
    logger.info(message, task_type)

def debug(message, task_type=None):
    """Log debug message."""
    logger.debug(message, task_type)

def warning(message, task_type=None):
    """Log warning message."""
    logger.warning(message, task_type)

def error(message, task_type=None):
    """Log error message."""
    logger.error(message, task_type)

def critical(message, task_type=None):
    """Log critical message."""
    logger.critical(message, task_type)
