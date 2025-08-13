# Enhanced Task Prioritization System v2.0

A sophisticated background task prioritization system with modular architecture that processes tasks based on user type (paid/free), processing time, and waiting time using a single Redis queue.

## 🏗️ Architecture

The system is now organized into focused modules for better maintainability:

- **`main.py`** - Clean entry point with menu system and CLI options
- **`config.py`** - All configuration settings and validation
- **`logger.py`** - Enhanced logging with colors and task-specific formatting
- **`task_manager.py`** - Task operations, priority calculation, and queue management
- **`dispatcher.py`** - Core dispatching logic and fairness enforcement
- **`analytics.py`** - Statistics, monitoring, and performance metrics
- **`demos.py`** - Demo scenario handling

## Features

✅ **Smart Prioritization**: Combines user type, processing time, and queue aging
✅ **Fairness Mechanism**: Ensures free users aren't completely starved  
✅ **Real-time Monitoring**: Detailed logging and statistics
✅ **Configurable Parameters**: Easy to tune priority weights
✅ **Error Handling**: Robust error handling and recovery
✅ **Single Queue**: All tasks managed in one Redis queue as required

## Priority Algorithm

The system calculates priority scores using:

```
Priority Score = Base Score + Short Task Bonus + Aging Bonus

- Base Score: 100 (paid) or 10 (free)
- Short Task Bonus: 50 / processing_time  
- Aging Bonus: wait_minutes * 3
```

## Quick Start

### 1. Install Dependencies

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install and start Redis (macOS)
brew install redis
brew services start redis

# Install and start Redis (Ubuntu/Debian)
sudo apt update
sudo apt install redis-server
sudo systemctl start redis

# Install and start Redis (Windows)
# Download Redis from: https://github.com/microsoftarchive/redis/releases
```

### 2. Run the System

```bash
cd "/Users/mac/Downloads/Task priorization task"
python main.py
```

### 3. Command Line Options

The system now supports command line options:

```bash
python main.py --help     # Show help information
python main.py --info     # Show system information
python main.py --test     # Run system diagnostics
python main.py --version  # Show version
```

### 4. Test the priority of free and paid tasks
```bash
python main.py
```

### Key Observations:

1. **Priority Calculation**: Even though the free task ranks low (#1847), fairness kicks in
2. **Fairness Enforcement**: After exactly 5 paid tasks, the system **forces** the free task
3. **Detailed Logging**: Shows exactly when and why fairness is triggered
4. **Analytics**: Real-time monitoring of queue composition and wait times
5. **Color Coding**: Different colors for paid (blue) and free (green) tasks in terminal

This proves the system **guarantees** free users won't be completely starved!

## 🏗️ Modular Architecture Benefits

### Clean Separation of Concerns
- **Configuration**: All settings centralized in `config.py`
- **Logging**: Reusable logging utilities with task-specific formatting
- **Task Management**: Queue operations isolated in `task_manager.py`
- **Analytics**: Monitoring and statistics in dedicated module
- **Dispatcher**: Core logic separated from presentation layer

### Easy Customization
```python
# Customize priority weights in config.py
PAID_USER_BONUS = 200      # Increase paid user advantage
AGING_FACTOR = 5           # Faster aging for waiting tasks
MAX_PAID_STREAK = 3        # More frequent fairness enforcement

# Use individual components
from task_manager import task_manager
from analytics import analytics

# Add tasks programmatically
task_manager.add_task("paid", 2.5)
stats = analytics.get_queue_stats()
```
## Configuration

You can customize the prioritization by modifying these constants in `config.py`:

```python
PAID_USER_BONUS = 100      # Base priority for paid users
FREE_USER_BONUS = 10       # Base priority for free users  
SHORT_TASK_MULTIPLIER = 50 # Bonus for shorter tasks
AGING_FACTOR = 3           # Points per minute waiting
MAX_PAID_STREAK = 5        # Max consecutive paid tasks
FAIRNESS_THRESHOLD = 0.3   # Minimum 30% free task ratio
```

## Testing Scenarios

### Scenario: Basic Prioritization
- Paid users get higher priority than free users
- Shorter tasks get priority over longer ones
- Tasks gain priority as they wait longer

## Monitoring & Logs

The system provides comprehensive logging:

- **Console Output**: Real-time task processing info
- **Log File**: `dispatcher.log` with detailed events  
- **Redis Stats**: Processing counters stored in Redis
- **Queue Stats**: Real-time queue composition

## Architecture Notes

- **Single Queue Design**: All tasks stored in one Redis list
- **Priority Calculation**: Done at dispatch time, not storage time
- **Fairness**: Implemented via streak tracking + queue composition analysis
- **Scalability**: Can handle thousands of tasks (limited by Redis memory)
- **Persistence**: Tasks persist across restarts (stored in Redis)

Stop the dispatcher with `Ctrl+C`.
