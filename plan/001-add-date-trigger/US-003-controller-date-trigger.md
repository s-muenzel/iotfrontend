# US-003 - Controller date trigger evaluation

## Feature
[001 - Add date triggers](../001-add-date-trigger.md)

## User Story
As a home user, I want the controller to evaluate date trigger bounds, so that configured activities run while the current timestamp is inside the selected window.

## Mermaid diagram
```mermaid
flowchart LR
  DB[(Loaded date trigger)] --> Scheduler[Existing once-per-minute check]
  Clock[Current timestamp] --> Compare{min <= now <= max?}
  Scheduler --> Compare
  Compare -->|yes| Run[Run activity]
  Compare -->|no| Wait[Wait for next check]
```

## Acceptance Criteria
- The controller recognizes `typ=date` and compares the current timestamp with the stored inclusive `min`/`max` bounds.
- The controller uses seconds relative to UTC 2000-01-01 00:00:00Z for the comparison.
- It evaluates date triggers using the existing once-per-minute scheduler; every matching check may run the activity.
- The trigger topic is ignored for date triggers.
- MQTT and daily `time` trigger behavior remains unchanged.

## Size Estimate
| Area | Estimated lines |
|---|---:|
| Implementation | 45 |
| Tests | 45 |
| Configuration | 0 |
| **Total** | **90 / 200 maximum** |

## Implementation Notes
- Independent of US-001 and US-002; the controller consumes the existing database representation.
- Extend trigger evaluation in [controler.py](../../../iotcontroler/controler.py) while preserving the existing time-trigger path.
- Add boundary and non-matching timestamp tests in [test_controller_actions.py](../../../iotcontroler/tests/test_controller_actions.py) or the existing focused controller test module.
- Document date trigger units and scheduler cadence in [README.md](../../../iotcontroler/README.md).

## Verification
- Run focused controller action and runtime tests.
- Test values immediately before, at both inclusive bounds, within, and after the date window.
- Confirm repeated checks inside the window follow the selected window behavior and do not alter MQTT/time triggers.
