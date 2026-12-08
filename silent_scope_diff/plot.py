from __future__ import annotations

from typing import Dict, Optional

from .core import EpicDrift


def plot_drift(drift: Dict[str, EpicDrift], ax=None, path: Optional[str] = None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = sorted(drift.values(), key=lambda e: (e.sdi or 0))
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    for y, e in enumerate(rows):
        ax.barh(y, e.baseline_effort, color="#1f3a5f", height=0.55, label="Baseline" if y == 0 else None)
        left = e.baseline_effort
        for val, col, lab in ((e.added, "#2a9d8f", "Added items"),
                              (e.re_estimated, "#e07b00", "Re-estimates"),
                              (e.reopened, "#c0392b", "Reopened")):
            ax.barh(y, val, left=left, color=col, height=0.55, label=lab if y == 0 else None)
            left += val
        sdi = f"SDI {e.sdi:.3f}" if e.sdi is not None else "SDI n/a"
        ax.text(left + 2, y, sdi, va="center", fontsize=9, fontweight="bold")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([e.epic for e in rows], fontsize=9)
    ax.set_xlabel("Effort (points)", fontsize=9)
    ax.set_xlim(0, max(e.baseline_effort + e.drift for e in rows) * 1.28)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.set_title("Scope at baseline vs. drift added since", fontsize=10)
    if own:
        fig.tight_layout()
        if path:
            fig.savefig(path)
        plt.close(fig)
    return ax

# Created by Avash Mohanty, 2026
