# Mapping an issue-tracker history export to the event log

Status: **untested against a live Jira or GitHub instance.** Field names differ by instance, so adapt the columns before use.

| Event log column | Typical source |
|---|---|
| `issue_id` | issue key |
| `epic` | parent epic / milestone name at the time of the event |
| `event_date` | changelog timestamp, date part (`YYYY-MM-DD`) |
| `event_type` | `created` from issue creation; `estimated` from a story-point/estimate field change; `described` from a description change (store the new length); `moved` from a parent/epic change; `closed` / `reopened` from status changes into and out of a Done category |
| `value` | new estimate, new description length, or new epic (see README) |
| `actor` | changelog author (use to filter automation) |
| `split_from` | parent key when you split an item (a link or a convention you apply) |

Sanitise before sharing any export: remove names, ticket titles and customer identifiers. Only the columns above are needed.

Created by Avash Mohanty, 2026
