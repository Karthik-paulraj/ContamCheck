"""stdlib logging setup with a verbose flag."""

from __future__ import annotations

import logging
import sys

_configured = False


def setup_logging(verbose: bool = False) -> None:
    """Idempotently configure a root logger for contamcheck.

    ``verbose=True`` shows INFO-level progress; the default shows WARNING+ so
    CLI/dashboard output stays clean.
    """
    global _configured
    if _configured:
        return
    level = logging.DEBUG if verbose else logging.WARNING
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger("contamcheck")
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(handler)
    root.propagate = False
    _configured = True


def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(f"contamcheck.{name}")
