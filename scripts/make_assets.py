"""Regenerate assets/sample_output.png and assets/linkedin_card.png from the synthetic sample events."""
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from card import make_card  # noqa: E402
from silent_scope_diff import diff, load_events  # noqa: E402
from silent_scope_diff.plot import plot_drift  # noqa: E402

ev = load_events(os.path.join(ROOT, "data/sample_events.csv"))
d = diff(ev, date(2026, 2, 2), date(2026, 4, 13), {"automation-bot"})
os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
plot_drift(d, path=os.path.join(ROOT, "assets/sample_output.png"))
make_card(
    os.path.join(ROOT, "assets/linkedin_card.png"), "silent-scope-diff",
    "Measure scope growth that never went through a change request.",
    ["Replay issue history to a baseline date",
     "Scope Drift Index per epic",
     "Splits, moves and descopes kept out of the score"],
    "Planted drift of 0.42 recovered exactly; one unfiltered bot edit shifts it to 0.44.",
    lambda ax: plot_drift(d, ax=ax),
)
print("assets written")

# Created by Avash Mohanty, 2026
