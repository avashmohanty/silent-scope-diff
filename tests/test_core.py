import json
import os
from datetime import date

import pytest

from silent_scope_diff import diff, load_events, snapshot, trend
from silent_scope_diff.core import Event

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, ASOF = date(2026, 2, 2), date(2026, 4, 13)


def ev(i, epic, day, kind, value="", actor="a", split=""):
    return Event(i, epic, date.fromisoformat(day), kind, str(value), actor, split)


def test_snapshot_replays_in_order_and_cuts_off_by_date():
    es = [ev("A", "E", "2026-01-01", "created", 5), ev("A", "E", "2026-02-01", "estimated", 8)]
    assert snapshot(es, date(2026, 1, 15))["A"].estimate == 5
    assert snapshot(es, date(2026, 2, 1))["A"].estimate == 8


def test_added_reestimated_reopened_sdi():
    es = [ev("A", "E", "2026-01-01", "created", 10), ev("B", "E", "2026-01-01", "created", 10),
          ev("B", "E", "2026-01-02", "closed"),
          ev("A", "E", "2026-02-10", "estimated", 13),     # +3
          ev("C", "E", "2026-02-11", "created", 4),        # +4 added
          ev("B", "E", "2026-02-12", "reopened")]          # +10 reopened
    d = diff(es, date(2026, 2, 1), date(2026, 3, 1))["E"]
    assert (d.added, d.re_estimated, d.reopened) == (4, 3, 10)
    assert d.sdi == pytest.approx(17 / 20)


def test_legitimate_split_is_neutral():
    es = [ev("P", "E", "2026-01-01", "created", 20)] + [
        ev(f"K{i}", "E", "2026-02-10", "created", 5, split="P") for i in range(4)] + [
        ev("P", "E", "2026-02-10", "estimated", 0)]
    d = diff(es, date(2026, 2, 1), date(2026, 3, 1))["E"]
    assert d.added == 0 and d.re_estimated == 0 and d.split_neutral == 20 and d.sdi == 0


def test_split_with_net_growth_counts_only_the_excess():
    es = [ev("P", "E", "2026-01-01", "created", 10)] + [
        ev(f"K{i}", "E", "2026-02-10", "created", 5, split="P") for i in range(3)]
    d = diff(es, date(2026, 2, 1), date(2026, 3, 1))["E"]
    assert d.added == 5 and d.split_neutral == 10


def test_descope_reported_not_negative_sdi():
    es = [ev("A", "E", "2026-01-01", "created", 10), ev("A", "E", "2026-02-10", "estimated", 6)]
    d = diff(es, date(2026, 2, 1), date(2026, 3, 1))["E"]
    assert d.descoped == 4 and d.sdi == 0


def test_move_is_reported_not_counted():
    es = [ev("A", "E1", "2026-01-01", "created", 10), ev("A", "E1", "2026-02-10", "moved", "E2")]
    r = diff(es, date(2026, 2, 1), date(2026, 3, 1))
    assert r["E1"].moved_out == 10 and r["E2"].moved_in == 10
    assert r["E1"].sdi == 0 and r["E2"].baseline_effort == 0 and r["E2"].sdi is None


def test_ignore_actors_drops_events():
    es = [ev("A", "E", "2026-01-01", "created", 10), ev("A", "E", "2026-02-10", "estimated", 12, actor="bot")]
    assert diff(es, date(2026, 2, 1), date(2026, 3, 1), {"bot"})["E"].re_estimated == 0
    assert diff(es, date(2026, 2, 1), date(2026, 3, 1))["E"].re_estimated == 2


def test_text_growth_flagged_but_not_in_sdi():
    es = [ev("A", "E", "2026-01-01", "created", 10), ev("A", "E", "2026-01-02", "described", 100),
          ev("A", "E", "2026-02-10", "described", 900)]
    d = diff(es, date(2026, 2, 1), date(2026, 3, 1))["E"]
    assert d.text_growth_items == ["A"] and d.sdi == 0


def test_asof_before_baseline_raises():
    with pytest.raises(ValueError):
        diff([], date(2026, 3, 1), date(2026, 2, 1))


def test_bad_event_type(tmp_path):
    p = tmp_path / "e.csv"
    p.write_text("issue_id,epic,event_date,event_type,value\nA,E,2026-01-01,exploded,1\n")
    with pytest.raises(ValueError, match="unknown event_type"):
        load_events(str(p))


def test_trend_is_non_decreasing_for_additive_changes():
    es = [ev("A", "E", "2026-01-01", "created", 10), ev("B", "E", "2026-02-10", "created", 2),
          ev("C", "E", "2026-02-24", "created", 3)]
    s = [sdi for _, _, sdi in trend(es, date(2026, 2, 1), date(2026, 3, 1))]
    assert s == sorted(s) and s[-1] == pytest.approx(0.5)


def test_sample_data_recovers_planted_sdi():
    gt = json.load(open(os.path.join(ROOT, "data/ground_truth.json")))
    es = load_events(os.path.join(ROOT, "data/sample_events.csv"))
    d = diff(es, BASE, ASOF, {"automation-bot"})
    for epic, want in gt["sdi"].items():
        assert d[epic].sdi == pytest.approx(want, abs=1e-9)
    tot = sum(e.drift for e in d.values()) / sum(e.baseline_effort for e in d.values())
    assert tot == pytest.approx(gt["portfolio_sdi"], abs=1e-3)
    noisy = diff(es, BASE, ASOF)
    assert noisy["Checkout Revamp"].sdi == pytest.approx(gt["sdi_if_bot_not_ignored"]["Checkout Revamp"])
    assert d["Checkout Revamp"].text_growth_items == ["C4"]
