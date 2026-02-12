"""
Multi-Agent Incident Response System
Main Entry Point
"""
import sys
import argparse
import logging
from orchestrator import Orchestrator
from config import Config

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format=Config.LOG_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/system.log')
    ]
)

logger = logging.getLogger(__name__)


def main():
    """Main application entry point"""
    parser = argparse.ArgumentParser(
        description="Multi-Agent Incident Response System powered by Amazon Nova 2 Lite"
    )
    parser.add_argument(
        '--demo-mode',
        action='store_true',
        help='Run in demo mode with simulated incidents'
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=300,
        help='Duration to run in seconds (default: 300)'
    )
    
    args = parser.parse_args()
    
    # Print banner
    print("\n" + "="*80)
    print("  AUTONOMOUS MULTI-AGENT INCIDENT RESPONSE SYSTEM")
    print("  Powered by Amazon Nova 2 Lite")
    print("="*80 + "\n")
    
    # Display configuration
    print("Configuration:")
    print(f"  • AWS Region: {Config.AWS_REGION}")
    print(f"  • Nova Model: {Config.NOVA_MODEL_ID}")
    print(f"  • Min Confidence for Execution: {Config.MIN_CONFIDENCE_FOR_EXECUTION}")
    print(f"  • Simulation Mode: {'Enabled' if Config.SIMULATION_MODE_ENABLED else 'Disabled'}")
    print(f"  • Monitor Interval: {Config.MONITOR_INTERVAL_SECONDS}s")
    print()
    
    # Create and start orchestrator
    orchestrator = Orchestrator()
    
    try:
        if args.demo_mode:
            logger.info(f"Running in demo mode for {args.duration} seconds")
            print(f"Demo mode: Running for {args.duration} seconds...\n")
            
            orchestrator.start()
            
            import time
            time.sleep(args.duration)
            
            orchestrator.stop()
            
            # Print summary
            status = orchestrator.get_status()
            print("\n" + "="*80)
            print("DEMO SUMMARY")
            print("="*80)
            print(f"Total Audit Reports: {status['audit_reports']}")
            print(f"Message Queue Stats: {status['message_queue']}")
            print("="*80 + "\n")
        else:
            # Run indefinitely
            orchestrator.run_forever()
            
    except KeyboardInterrupt:
        logger.info("Shutdown requested by user")
        orchestrator.stop()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        orchestrator.stop()
        sys.exit(1)


if __name__ == "__main__":
    main()
