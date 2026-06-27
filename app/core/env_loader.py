"""Load environment variables from a project-root .env file."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def load_dotenv_file(project_root: Path) -> None:
    """Load ``.env`` from the project root if python-dotenv is installed."""
    env_path = project_root / ".env"
    if not env_path.exists():
        return

    try:
        from dotenv import load_dotenv
    except ImportError:
        logger.warning(
            "Found .env at %s but python-dotenv is not installed. "
            "Run: pip install python-dotenv",
            env_path,
        )
        return

    load_dotenv(env_path, override=False)
    logger.debug("Loaded environment from %s", env_path)
