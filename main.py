import sys
from logger import logger

try:
    from config import validate_config
    from task_manager import task_manager
    from analytics import analytics
    from dispatcher import dispatcher
    from demo import demo_manager
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Please ensure all required modules are present and Redis is available.")
    sys.exit(1)


def main():
    """
    Main entry point for the Task Prioritization System.
    
    Provides a menu-driven interface for different demonstration scenarios
    and starts the task dispatcher to process tasks.
    """
    try:
        # Validate configuration
        validate_config()
        logger.info("✅ Configuration validated successfully")
        
        # Show welcome message
        print("🎯 Task Prioritization System v2.0")
        print("Intelligent task processing with fairness guarantees")
        print("-" * 50)

       
        print("\\n🚀 Running Regular Demo...")
        logger.log_demo_start("regular")
        demo_manager.run_regular_demo()
        demo_manager.add_runtime_tasks()
        
        # Start the task dispatcher
        print("\\n🚀 Starting Task Dispatcher...")
        print("Press Ctrl+C to stop the system gracefully")
        print("-" * 50)
        
        dispatcher.run()
        
    except KeyboardInterrupt:
        print("\\n\\n⏹️  System stopped by user")
        logger.log_system_shutdown("user")
        
    except Exception as e:
        print(f"\\n❌ System error: {e}")
        logger.error(f"System error: {e}")
        logger.log_system_shutdown("error")
        sys.exit(1)


def show_system_info():
    """Display system information and component status."""
    print("\\n📋 SYSTEM INFORMATION")
    print("=" * 40)
    
    try:
        # Test Redis connectivity
        queue_length = task_manager.get_queue_length()
        print(f"✅ Redis Connection: OK")
        print(f"📊 Current Queue Length: {queue_length}")
        
        # Show configuration
        from config import (
            REDIS_HOST, REDIS_PORT, PAID_USER_BONUS, FREE_USER_BONUS,
            MAX_PAID_STREAK, FAIRNESS_THRESHOLD
        )
        
        print(f"🔧 Redis Server: {REDIS_HOST}:{REDIS_PORT}")
        print(f"💰 Paid User Bonus: {PAID_USER_BONUS}")
        print(f"🆓 Free User Bonus: {FREE_USER_BONUS}")
        print(f"⚖️  Max Paid Streak: {MAX_PAID_STREAK}")
        print(f"📊 Fairness Threshold: {FAIRNESS_THRESHOLD:.1%}")
        
        # Show processing stats
        stats = analytics.get_processing_stats()
        if stats["total"] > 0:
            print(f"\\n📈 PROCESSING STATISTICS")
            print(f"   Total Processed: {stats['total']}")
            print(f"   Paid: {stats['paid']} ({stats['paid_ratio']:.1%})")
            print(f"   Free: {stats['free']} ({stats['free_ratio']:.1%})")
        
    except Exception as e:
        print(f"❌ System check failed: {e}")
    
    print("=" * 40)


def run_diagnostics():
    """Run system diagnostics to check all components."""
    print("\\n🔍 RUNNING SYSTEM DIAGNOSTICS")
    print("=" * 40)
    
    diagnostics = {
        "Redis Connection": False,
        "Task Manager": False,
        "Analytics": False,
        "Dispatcher": False,
        "Demo Manager": False
    }
    
    try:
        # Test Redis
        task_manager.redis.ping()
        diagnostics["Redis Connection"] = True
        print("✅ Redis connection: OK")
    except Exception as e:
        print(f"❌ Redis connection: FAILED ({e})")
    
    try:
        # Test Task Manager
        test_id = task_manager.add_task("paid", 1.0, "diagnostic-test")
        task_manager.remove_task_by_id(test_id)
        diagnostics["Task Manager"] = True
        print("✅ Task Manager: OK")
    except Exception as e:
        print(f"❌ Task Manager: FAILED ({e})")
    
    try:
        # Test Analytics
        stats = analytics.get_queue_stats()
        diagnostics["Analytics"] = True
        print("✅ Analytics: OK")
    except Exception as e:
        print(f"❌ Analytics: FAILED ({e})")
    
    try:
        # Test Dispatcher
        _ = dispatcher.get_status()
        diagnostics["Dispatcher"] = True
        print("✅ Dispatcher: OK")
    except Exception as e:
        print(f"❌ Dispatcher: FAILED ({e})")
    
    try:
        # Test Demo Manager
        demo_manager.clear_all_data()
        diagnostics["Demo Manager"] = True
        print("✅ Demo Manager: OK")
    except Exception as e:
        print(f"❌ Demo Manager: FAILED ({e})")
    
    print("=" * 40)
    all_good = all(diagnostics.values())
    if all_good:
        print("🎉 All systems operational!")
    else:
        print("⚠️  Some components have issues. Check the errors above.")
    
    return all_good


if __name__ == "__main__":
    # Handle command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command in ["--help", "-h", "help"]:
            print(__doc__)
            sys.exit(0)
            
        elif command in ["--info", "-i", "info"]:
            show_system_info()
            sys.exit(0)
            
        elif command in ["--test", "-t", "test"]:
            success = run_diagnostics()
            sys.exit(0 if success else 1)
            
        elif command in ["--version", "-v", "version"]:
            print("Task Prioritization System v2.0")
            print("Refactored modular architecture")
            sys.exit(0)
            
        else:
            print(f"Unknown command: {command}")
            print("Use --help for available options")
            sys.exit(1)
    
    # Run the main application
    main()