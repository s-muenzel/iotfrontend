# US-003 - Execute all actions for a triggered activity

## Feature
[001 - Multiple actions per activity](../001-multiple-activity-actions.md)

## User Story
As a home automation operator, I want every action attached to an activity to be attempted when its trigger matches and conditions pass, so that one activity can perform multiple operations.

## Mermaid diagram

```mermaid
flowchart TD
    Load[Load activity and all action rows] --> Trigger{Trigger matches?}
    Trigger -->|No| Idle[No execution]
    Trigger -->|Yes| Conditions{All conditions pass?}
    Conditions -->|No| Idle
    Conditions -->|Yes| Actions[Attempt each attached action]
    Actions -->|All succeed| Record[Record one successful activity]
    Actions -->|First failure| Stop[Stop remaining actions and log context]
```

## Acceptance Criteria

- `load_activities()` retains every `activity_actions` row for each enabled activity rather than overwriting earlier rows.
- When a trigger matches and all conditions pass, the controller attempts every attached action; no execution order is guaranteed.
- If an action raises/fails, later actions are not attempted, and the failure is logged with enough activity/action context to diagnose it.
- Failed conditions still prevent all actions from running.
- A fully successful activity increments its counter and records its history once, regardless of action count; a partial failure is not counted as a successful activity.
- Existing single-action activities retain their current action behavior.

## Size Estimate

| Area | Estimated lines |
|---|---:|
| Implementation | 75 |
| Tests | 80 |
| Configuration | 0 |
| **Total** | **155 / 200 maximum** |

## Implementation Notes

- Update `iotcontroler/controler.py` functions `load_activities()`, `run_activity()`, and `do_action()` so action dispatch is distinct from activity-level success history/counter updates.
- Do not add a database ordering guarantee; tests should assert attempts and outcomes without requiring a specific action order.
- Add controller tests in `iotcontroler/tests/test_controller_actions.py` and, if needed, a focused runtime test module. Keep this story entirely in the separate controller repository.
- Update `iotcontroler/README.md` to document that a passing activity can execute multiple configured actions.
- MQTT failure notification is handled by [US-004](US-004-publish-action-failures.md).

## Verification

- From `iotcontroler`, run `pytest tests/test_controller_actions.py`.
- Test one and multiple successful actions, failed conditions, first-failure stopping behavior, and single activity-history/counter updates.
- Run the controller's existing full test suite.
