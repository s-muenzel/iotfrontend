# 001 - Add date triggers

## Summary
Add a `date` activity trigger across `iotfrontend` and `iotcontroler`. The frontend will allow users to select the trigger and enter local date/time bounds; it will convert and persist those bounds as seconds since the UTC epoch 2000-01-01 00:00:00Z. The controller will evaluate the stored inclusive timestamp window. The existing database ENUM already accepts `date`, and `topic` is unused for this trigger.

## Mermaid diagram
```mermaid
flowchart LR
  User[Home user] --> Form[iotfrontend activity form]
  Form -->|Europe/Berlin date/time| Convert[Convert to seconds since UTC 2000-01-01]
  Convert -->|typ=date, topic empty, min/max| DB[(activity_trigger)]
  DB --> Controller[iotcontroler]
  Controller -->|once per minute: now in inclusive window| Activity[Run activity]
```

## Goals
- Make `date` selectable when creating and editing an activity trigger.
- Accept and display minimum and maximum date/time values in the `Europe/Berlin` timezone.
- Persist `min` and `max` as seconds since UTC 2000-01-01 00:00:00Z; do not use `topic`.
- Run an activity whenever the controller's existing minute check finds the current timestamp within the inclusive date window.
- Preserve existing MQTT and `time` trigger behavior.

## Implementation Steps
| Step | Change | Dependencies |
|---|---|---|
| 1 | Extend frontend trigger selection, typed date/time input display, conversion, validation, and create/edit persistence; add focused form and route tests. | None |
| 2 | Add controller date-window evaluation to the existing scheduler; add focused tests for bounds and matching/non-matching timestamps. | None |
| 3 | Document trigger storage, timezone, and controller cadence in the frontend and controller READMEs; run focused test suites for both repositories. | Steps 1 and 2 |

## Relevant Files
- Frontend trigger type, conversion schema, and validation: [action_form.py](../action_form.py)
- Frontend create/edit form submission and rendering: [routes_actions.py](../routes_actions.py), [action.htm](../templates/action.htm)
- Shared input controls and type-dependent behavior: [typed_value.htm](../templates/partials/typed_value.htm), [action-form.js](../static/action-form.js)
- Existing generic trigger persistence and retrieval: [database.py](../database.py)
- Frontend tests: [test_action_form.py](../tests/test_action_form.py), [test_activity_form_routes.py](../tests/test_activity_form_routes.py)
- Controller trigger evaluation and scheduler: [controler.py](../../iotcontroler/controler.py)
- Controller tests: [test_controller_actions.py](../../iotcontroler/tests/test_controller_actions.py), [test_controller_runtime.py](../../iotcontroler/tests/test_controller_runtime.py)
- User-facing documentation: [frontend README](../README.md), [controller README](../../iotcontroler/README.md)

## Verification
- Verify a valid `date` trigger is accepted and saved with `typ=date`, an empty topic, and integer min/max seconds from the UTC 2000 epoch.
- Verify create and edit forms render date/time controls and convert saved values back to `Europe/Berlin` local date/time.
- Verify nonexistent `Europe/Berlin` local times are rejected and ambiguous times resolve to the earliest occurrence.
- Verify invalid or missing date values are reported by form validation rather than silently stored.
- Verify controller matching at both inclusive bounds, within the window, and outside it; preserve existing MQTT and `time` trigger tests.
- Run the focused frontend test files and controller action/runtime test files.

## Decisions
- Firing behavior: treat `min`/`max` as an inclusive window; run on each matching scheduler check, consistent with the controller's existing time-window behavior.
- Timezone: interpret and display input in `Europe/Berlin`; the stored second count is relative to UTC 2000-01-01 00:00:00Z.
- Precision: keep the current once-per-minute scheduler cadence and minute-level date/time input.
- Daylight saving time: reject nonexistent `Europe/Berlin` local date/time values; resolve ambiguous values to the earliest occurrence.
- Topic: store it empty and do not use it for `date`.
- Database schema: no migration is planned because the `activity_trigger.typ` ENUM already supports `date`.
- User stories will be drafted after approval of this feature plan.

## User Stories
- [US-001 - Date/time conversion and validation](001-add-date-trigger/US-001-date-time-conversion.md)
- [US-002 - Date trigger form controls](001-add-date-trigger/US-002-date-trigger-form.md)
- [US-003 - Controller date trigger evaluation](001-add-date-trigger/US-003-controller-date-trigger.md)
