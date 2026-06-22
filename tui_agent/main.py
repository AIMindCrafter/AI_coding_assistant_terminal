import sys
import argparse
from tui_agent.backend.utils import setup_logger, load_config
from tui_agent.frontend.app import AgentApp

def main():
    """Main CLI entrypoint for running the TUI agent."""
    parser = argparse.ArgumentParser(description="TUI Coding Agent - Terminal-based autonomous developer")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    parser.add_argument("--model", type=str, help="Specific LLM model to use")
    args = parser.parse_args()

    # Setup application logging
    logger = setup_logger(debug=args.debug)
    logger.info("Starting TUI Agent...")

    # Load configurations (API keys, workspace settings, etc.)
    config = load_config(model=args.model)

    # Initialize and run Textual app
    try:
        app = AgentApp(config=config)
        app.run()
    except Exception as e:
        logger.exception("Application crashed")
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
