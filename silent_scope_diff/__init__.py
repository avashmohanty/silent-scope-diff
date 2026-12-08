"""silent-scope-diff: measure scope growth that never went through a change request."""
from .core import (  # noqa: F401
    Event, EpicDrift, load_events, snapshot, diff, trend, render_markdown,
)

__version__ = "0.1.0"

# Created by Avash Mohanty, 2026
