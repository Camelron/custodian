"""Example script for running the custodian agent persistently."""

import time
import select
import sys
import schedule
from datetime import datetime
from custodian.agent import CustodianAgent


def get_user_input() -> str | None:
    """Get user input in a non-blocking way (cross-platform).
    
    Returns:
        User input string if available, None if no input
    """
    if sys.platform == "win32":
        # Windows: use msvcrt for non-blocking input
        import msvcrt
        if msvcrt.kbhit():
            return input()
        time.sleep(0.1)  # Small delay to prevent CPU spinning
    else:
        # Unix-like systems: use select
        readable, _, _ = select.select([sys.stdin], [], [], 0.1)
        if readable:
            return sys.stdin.readline().strip()
    
    return None


def main():
    """Run the custodian agent with periodic check-ins and interactive input."""
    import sys
    import os
    
    # Check for debug mode from command line args or environment variable
    debug = False
    if len(sys.argv) > 1 and sys.argv[1].lower() in ("--debug", "debug", "-d"):
        debug = True
    else:
        debug = os.getenv("DEBUG", "false").lower() in ("true", "1", "yes")
    
    print("Starting Custodian Agent...")
    agent = CustodianAgent(model_provider="gemini", debug=debug)
    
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
            print("You: ", end="", flush=True)
        except Exception as e:
            print(f"Error during check: {e}")
            print("You: ", end="", flush=True)
    
    # Schedule periodic check-ins
    schedule.every(1).hours.do(proactive_check)
    
    # Do an initial check
    proactive_check()
    
    print("\nCustodian is now running persistently.")
    print("Type your messages and press Enter to chat. Press Ctrl+C to stop.\n")
    print("You: ", end="", flush=True)
    
    # Keep running with interactive input
    try:
        while True:
            # Run any scheduled tasks
            schedule.run_pending()
            
            # Check for user input
            user_input = get_user_input()
            if user_input and user_input.strip():
                try:
                    response = agent.run(user_input, thread_id="persistent_thread")
                    print(f"[Custodian]: {response}\n")
                except Exception as e:
                    print(f"Error: {e}\n")
                print("You: ", end="", flush=True)
                    
    except KeyboardInterrupt:
        print("\n\nShutting down Custodian Agent. Goodbye!")


if __name__ == "__main__":
    main()
