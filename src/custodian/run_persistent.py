"""Example script for running the custodian agent persistently."""

import time
import schedule
from datetime import datetime
from custodian.agent import CustodianAgent


def main():
    """Run the custodian agent with periodic check-ins."""
    print("Starting Custodian Agent...")
    agent = CustodianAgent(model_provider="gemini")
    
    def proactive_check():
        """Periodic check-in by the agent."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[{timestamp}] Custodian performing proactive check...")
        
        try:
            response = agent.run(
                "Check for any pending tasks, reminders, or actions that need attention. "
                "If nothing is urgent, just confirm everything is okay.",
                thread_id="persistent_thread"
            )
            print(f"[Custodian]: {response}\n")
        except Exception as e:
            print(f"Error during check: {e}")
    
    # Schedule periodic check-ins
    schedule.every(1).hours.do(proactive_check)
    
    # Do an initial check
    proactive_check()
    
    print("\nCustodian is now running persistently.")
    print("Press Ctrl+C to stop.\n")
    
    # Keep running
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute if scheduled tasks should run
    except KeyboardInterrupt:
        print("\n\nShutting down Custodian Agent. Goodbye!")


if __name__ == "__main__":
    main()
