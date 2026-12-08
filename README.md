# silent-scope-diff

Measure scope growth that never went through a change request.

![Stacked horizontal bars for three epics showing baseline scope plus added items, re-estimates and reopened work, labelled with Scope Drift Index values 0.420, 0.175 and 0.000.](assets/sample_output.png)

![Social card for silent-scope-diff: scope drift bars per epic with the measured result that planted drift of 0.42 was recovered exactly.](assets/linkedin_card.png)

## Problem
- Scope rarely arrives as a formal change request. It arrives as bumped estimates, reopened items and tickets added after commitment.
- A burn-up chart shows progress against a target that may have moved. Nobody can show a sponsor by how much.

## Approach
- Input: an issue **event log** (created, estimated, described, moved, closed, reopened) as CSV.
- The tool replays history to a **baseline date** and to **today**, then diffs the two states per epic:
  - $SDI = \frac{added + re\text{-}estimated + reopened}{baseline\ effort}$
- Reported but kept out of SDI: descoping, epic moves, description growth (a weak proxy), and **legitimate splits** (a parent replaced by children of equal total effort adds nothing).
- `--ignore-actors` drops automation noise (e.g. a bot normalising estimates).
- Also writes a weekly SDI trend per epic. Standard library only; matplotlib optional.

## Measured result (synthetic benchmark)
Run on `data/sample_events.csv`: 37 **synthetic** events across 3 epics, baseline 2026-02-02, as-of 2026-04-13.

| Epic | Baseline | Added | Re-est. | Reopened | SDI (planted) | SDI (tool) |
|---|---:|---:|---:|---:|---:|---:|
| Checkout Revamp | 100 | 21 | 13 | 8 | 0.420 | 0.420 |
| Mobile Onboarding | 40 | 5 | 2 | 0 | 0.175 | 0.175 |
| Reporting Module | 100 | 0 | 0 | 0 | 0.000 | 0.000 |

- Portfolio SDI: 49 points of drift on 240 baseline = **0.204**.
- A 20-point item split into 20 points of children correctly scores **zero** drift. A -5 descope and a moved item are reported separately.
- One unfiltered bot edit (+2) moves Checkout Revamp from 0.420 to 0.440. That is why `--ignore-actors` exists.
- Caveat: exact recovery on planted data validates the logic, not the usefulness of SDI on real projects. SDI depends on baseline estimates that are often wrong in the first place.

## Quick start
```bash
pip install -r requirements.txt
python -m silent_scope_diff data/sample_events.csv --baseline 2026-02-02 --as-of 2026-04-13 --ignore-actors automation-bot --out out
python -m pytest -q
```
Event log columns: `issue_id, epic, event_date, event_type, value, actor, split_from`. See `docs/jira_mapping.md`.

## Limits
- No live Jira or GitHub connector is included. You export your history to the CSV schema (mapping guide is untested against a live instance).
- Teams that do not estimate get only the added-items and reopened signals.
- Text growth is a rough proxy, so it is flagged, not scored.
- SDI shows that the target moved, not whether the change was agreed or justified.

## License
MIT. All sample data is synthetic.

Created by Avash Mohanty, 2026
