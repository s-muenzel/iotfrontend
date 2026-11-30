# US-001 - Date/time conversion and validation

## Feature
[001 - Add date triggers](../001-add-date-trigger.md)

## User Story
As a home user configuring an activity, I want date/time bounds interpreted consistently, so that stored trigger values identify the intended moments.

## Mermaid diagram
```mermaid
flowchart LR
  Input[Europe/Berlin local date/time] --> Validate[Validate required, ordered bounds and DST cases]
  Validate -->|valid| Convert[Convert to seconds from UTC 2000-01-01]
  Convert --> Store[Canonical min/max values]
  Validate -->|invalid| Error[Return validation error]
```

## Acceptance Criteria
- The trigger validator recognizes `date` while retaining existing `mqtt` and `time` behavior.
- Both date bounds are required and are converted to integer seconds from UTC 2000-01-01 00:00:00Z.
- Input is interpreted as `Europe/Berlin` wall time, independent of the browser's timezone.
- Nonexistent local times are rejected; ambiguous local times resolve to the earliest occurrence.
- A minimum later than the maximum is rejected with a validation error.
- Valid date values round-trip between local date/time input and their canonical stored values.

## Size Estimate
| Area | Estimated lines |
|---|---:|
| Implementation | 65 |
| Tests | 45 |
| Configuration | 0 |
| **Total** | **110 / 200 maximum** |

## Implementation Notes
- Add a focused conversion/validation helper in [action_form.py](../../action_form.py), following existing form validation conventions.
- Keep date handling separate from the current daily `time` trigger's seconds-since-midnight conversion.
- Add unit coverage in [test_action_form.py](../../tests/test_action_form.py) for UTC conversion, inclusive chronology validation, and DST edge cases.
- This story provides the server-side contract; UI controls are introduced in US-002.

## Verification
- Run the focused action-form unit tests.
- Verify values around UTC epoch and Berlin daylight-saving transitions, including rejection of nonexistent input and earliest-occurrence resolution for ambiguous input.
- Verify reversed and missing bounds return validation errors.
