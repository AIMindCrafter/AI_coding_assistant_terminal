import os
import logging
from dotenv import load_dotenv

def load_config(model: str = None) -> dict:
    """Loads env variables and maps model/agent configuration."""
    load_dotenv()
    return {
        "model": model or os.getenv("DEFAULT_MODEL", "gemini-1.5-flash"),
        "api_keys": {
            "google": os.getenv("GEMINI_API_KEY"),
            "openai": os.getenv("OPENAI_API_KEY"),
            "anthropic": os.getenv("ANTHROPIC_API_KEY"),
        },
        "safety_mode": os.getenv("SAFETY_MODE", "interactive"),
    }

def setup_logger(debug: bool = False) -> logging.Logger:
    """Configures application logger."""
    logger = logging.getLogger("tui_agent")
    level = logging.DEBUG if debug else logging.INFO
    logger.setLevel(level)

    if not logger.handlers:
        log_file = os.path.expanduser("~/.tui_agent.log")
        try:
            fh = logging.FileHandler(log_file)
            fh.setLevel(level)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            fh.setFormatter(formatter)
            logger.addHandler(fh)
        except Exception:
            logger.addHandler(logging.NullHandler())
            
    return logger

class TokenManager:
    """Helper to count token usages (placeholder simulation)."""
    def __init__(self, limit: int = 128000):
        self.limit = limit
        self.used = 0

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def add_usage(self, text: str) -> None:
        self.used += self.count_tokens(text)

    def is_over_limit(self) -> bool:
        return self.used >= self.limit
