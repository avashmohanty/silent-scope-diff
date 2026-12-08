"""Generate the SYNTHETIC sample event log (fictional epics, issues, and actors).

Planted ground truth (baseline 2026-02-02, as-of 2026-04-13):
  Checkout Revamp   : baseline 100; +21 added, +13 re-estimated, +8 reopened  -> SDI 0.42
                      (a bot also nudges one estimate +2; ignored with --ignore-actors automation-bot)
  Reporting Module  : baseline 100; one 20-pt item split into 20 pts of children (neutral),
                      one -5 descope, one item moved out                       -> SDI 0.00
  Mobile Onboarding : baseline 40;  +5 added, +2 re-estimated; one item moved in -> SDI 0.175
"""
import csv

HEADER = ["issue_id", "epic", "event_date", "event_type", "value", "actor", "split_from"]
E = []


def ev(issue, epic, day, kind, value="", actor="pm_a", split=""):
    E.append([issue, epic, day, kind, value, actor, split])


def created(epic, prefix, estimates, day="2026-01-12"):
    for i, est in enumerate(estimates, start=1):
        ev(f"{prefix}{i}", epic, day, "created", est, "pm_a")


CO, RP, MO = "Checkout Revamp", "Reporting Module", "Mobile Onboarding"

# ---- baseline items (created before the 2026-02-02 baseline) ----
created(CO, "C", [20, 15, 15, 10, 10, 10, 8, 12])
created(RP, "R", [30, 20, 30, 20])
created(MO, "M", [8, 8, 8, 8, 8])
for i in ("C1", "C2", "C7"):
    ev(i, CO, "2026-01-30", "closed", "", "eng_b")
ev("C4", CO, "2026-01-12", "described", 120, "pm_a")

# ---- post-baseline changes ----
ev("C3", CO, "2026-02-20", "estimated", 21, "pm_a")          # +6
ev("C9", CO, "2026-02-25", "created", 13, "pm_a")            # +13 added
ev("C7", CO, "2026-03-10", "reopened", "", "eng_b")          # +8 reopened
ev("C5", CO, "2026-03-05", "estimated", 17, "pm_a")          # +7
ev("C10", CO, "2026-03-18", "created", 8, "pm_a")            # +8 added
ev("C6", CO, "2026-03-20", "estimated", 12, "automation-bot")  # +2 (bot noise)
ev("C4", CO, "2026-03-22", "described", 900, "pm_a")         # text growth only

ev("R2a", RP, "2026-03-01", "created", 8, "pm_a", "R2")
ev("R2b", RP, "2026-03-01", "created", 7, "pm_a", "R2")
ev("R2c", RP, "2026-03-01", "created", 5, "pm_a", "R2")
ev("R2", RP, "2026-03-01", "estimated", 0, "pm_a")
ev("R2", RP, "2026-03-01", "closed", "", "pm_a")
ev("R3", RP, "2026-03-08", "estimated", 25, "pm_a")          # descoped 5
ev("R4", RP, "2026-03-15", "moved", MO, "pm_a")              # moved out of Reporting

ev("M2", MO, "2026-03-12", "estimated", 10, "pm_a")          # +2
ev("M6", MO, "2026-04-01", "created", 5, "pm_a")             # +5 added


def main(path="data/sample_events.csv"):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        w.writerows(E)
    print(f"wrote {len(E)} events to {path}")


if __name__ == "__main__":
    main()

# Created by Avash Mohanty, 2026
