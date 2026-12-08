"""Replay an issue event log to a baseline date and today, then diff scope per epic.

Event log CSV columns:
    issue_id, epic, event_date, event_type, value, actor, split_from
event_type:
    created      value = estimate (number); epic required; split_from optional (parent issue id)
    estimated    value = new estimate
    described    value = new description length in characters
    moved        value = new epic
    closed       (no value)
    reopened     (no value)

Scope Drift Index (per epic):
    SDI = (added + re_estimated + reopened) / baseline_effort
Description growth, descoping, moves, and legitimate splits are reported but NOT in SDI.
Standard library only.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional, Set

REQUIRED = ("issue_id", "epic", "event_date", "event_type", "value")
TYPES = {"created", "estimated", "described", "moved", "closed", "reopened"}


@dataclass(frozen=True)
class Event:
    issue_id: str
    epic: str
    when: date
    kind: str
    value: str
    actor: str
    split_from: str


@dataclass
class Issue:
    epic: str
    estimate: float = 0.0
    desc_len: int = 0
    done: bool = False
    split_from: str = ""


@dataclass
class EpicDrift:
    epic: str
    baseline_effort: float = 0.0
    added: float = 0.0
    re_estimated: float = 0.0
    reopened: float = 0.0
    descoped: float = 0.0
    split_neutral: float = 0.0
    moved_in: float = 0.0
    moved_out: float = 0.0
    text_growth_items: List[str] = field(default_factory=list)

    @property
    def drift(self) -> float:
        return self.added + self.re_estimated + self.reopened

    @property
    def sdi(self) -> Optional[float]:
        return self.drift / self.baseline_effort if self.baseline_effort > 0 else None


def load_events(path: str) -> List[Event]:
    with open(path, newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        miss = [c for c in REQUIRED if c not in (rd.fieldnames or [])]
        if miss:
            raise ValueError(f"missing columns: {', '.join(miss)}")
        out = []
        for i, r in enumerate(rd, start=2):
            kind = r["event_type"].strip().lower()
            if kind not in TYPES:
                raise ValueError(f"row {i}: unknown event_type {kind!r}")
            out.append(Event(r["issue_id"].strip(), r["epic"].strip(), date.fromisoformat(r["event_date"].strip()),
                             kind, (r["value"] or "").strip(), (r.get("actor") or "").strip(),
                             (r.get("split_from") or "").strip()))
        return out


def snapshot(events: Iterable[Event], on: date, ignore_actors: Optional[Set[str]] = None) -> Dict[str, Issue]:
    """State of every issue as of `on` (inclusive). Events by ignored actors are dropped entirely."""
    ignore = {a.lower() for a in (ignore_actors or set())}
    state: Dict[str, Issue] = {}
    ordered = sorted(enumerate(events), key=lambda t: (t[1].when, t[0]))
    for _, e in ordered:
        if e.when > on or e.actor.lower() in ignore:
            continue
        if e.kind == "created":
            state[e.issue_id] = Issue(e.epic, float(e.value or 0), 0, False, e.split_from)
        elif e.issue_id not in state:
            continue
        elif e.kind == "estimated":
            state[e.issue_id].estimate = float(e.value)
        elif e.kind == "described":
            state[e.issue_id].desc_len = int(float(e.value))
        elif e.kind == "moved":
            state[e.issue_id].epic = e.value
        elif e.kind == "closed":
            state[e.issue_id].done = True
        elif e.kind == "reopened":
            state[e.issue_id].done = False
    return state


def diff(events: List[Event], baseline: date, as_of: date,
         ignore_actors: Optional[Set[str]] = None) -> Dict[str, EpicDrift]:
    if as_of < baseline:
        raise ValueError("as_of must be on or after baseline")
    base = snapshot(events, baseline, ignore_actors)
    cur = snapshot(events, as_of, ignore_actors)
    epics: Dict[str, EpicDrift] = defaultdict(lambda: EpicDrift(""))

    def ep(name: str) -> EpicDrift:
        d = epics[name]
        d.epic = name
        return d

    children: Dict[str, List[str]] = defaultdict(list)
    for iid, it in cur.items():
        if iid not in base and it.split_from in base:
            children[it.split_from].append(iid)

    for iid, b in base.items():
        ep(b.epic).baseline_effort += b.estimate
        c = cur[iid]
        if iid not in children:
            delta = c.estimate - b.estimate
            if delta > 0:
                ep(b.epic).re_estimated += delta
            elif delta < 0:
                ep(b.epic).descoped += -delta
        if b.done and not c.done:
            ep(b.epic).reopened += c.estimate
        if c.epic != b.epic:
            ep(b.epic).moved_out += c.estimate
            ep(c.epic).moved_in += c.estimate
        growth = c.desc_len - b.desc_len
        if growth >= 300 and growth >= max(b.desc_len, 1):
            ep(b.epic).text_growth_items.append(iid)

    for iid, it in cur.items():
        if iid in base or it.split_from in base:
            continue
        ep(it.epic).added += it.estimate

    for parent, kids in children.items():
        kid_total = sum(cur[k].estimate for k in kids)
        base_est = base[parent].estimate
        d = ep(base[parent].epic)
        d.added += max(0.0, kid_total - base_est)
        d.split_neutral += min(kid_total, base_est)
        d.descoped += max(0.0, base_est - kid_total)

    return dict(epics)


def trend(events: List[Event], baseline: date, as_of: date, step_days: int = 7,
          ignore_actors: Optional[Set[str]] = None):
    rows = []
    d = baseline + timedelta(days=step_days)
    dates = []
    while d < as_of:
        dates.append(d)
        d += timedelta(days=step_days)
    dates.append(as_of)
    for day in dates:
        for name, e in sorted(diff(events, baseline, day, ignore_actors).items()):
            rows.append((day, name, e.sdi))
    return rows


def render_markdown(drift: Dict[str, EpicDrift], baseline: date, as_of: date) -> str:
    rows = sorted(drift.values(), key=lambda e: -(e.sdi or -1))
    tb = sum(e.baseline_effort for e in rows)
    td = sum(e.drift for e in rows)
    lines = [
        f"# Scope drift report: baseline {baseline} vs {as_of}", "",
        f"Portfolio SDI: **{td / tb:.3f}** ({td:g} points of drift on {tb:g} baseline)" if tb else "No baseline effort.",
        "", "SDI = (added + re-estimated + reopened) / baseline effort. It shows that the target moved, not why.", "",
        "| Epic | Baseline | Added | Re-est. | Reopened | **SDI** | Descoped | Split (neutral) | Moved in/out | Text-growth items |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for e in rows:
        sdi = f"{e.sdi:.3f}" if e.sdi is not None else "n/a"
        lines.append(f"| {e.epic} | {e.baseline_effort:g} | {e.added:g} | {e.re_estimated:g} | {e.reopened:g} | "
                     f"**{sdi}** | {e.descoped:g} | {e.split_neutral:g} | {e.moved_in:g}/{e.moved_out:g} | "
                     f"{', '.join(e.text_growth_items) or '-'} |")
    lines += ["", "Not in SDI: description growth (weak proxy), descoping, epic moves, and splits that add no net effort.",
              "Treat a high SDI as a prompt to ask which changes were agreed and which were not."]
    return "\n".join(lines) + "\n"

# Created by Avash Mohanty, 2026
