# 001 - Multiple actions per activity

## Summary

Allow each activity to have one or more related rows in `activity_actions`.
The frontend will load, display, create, and edit all attached actions, including
an optional **Aktion** column in the activities table. The separate
`iotcontroler` repository will load all action rows and attempt them after an
activity's trigger and conditions match. Execution stops at the first failed
action, with diagnostic logging and a short error published on MQTT topic
`FEHLER`. `iotfrontend` will keep up to 10 errors, show unacknowledged errors,
and retain acknowledged entries behind a small indicator that can reopen them.
This history will extend the existing frontend error banner/dialog and
`Fehlermeldung()` handling into one shared experience, not add a separate
activity-page error UI. An entry can be cleared individually; the indicator is
hidden when no entries remain.

The current workspace contains `iotfrontend` only. Controller changes and
controller tests must be implemented and verified in the adjacent
`iotcontroler` repository (`../iotcontroler`), not in this workspace.

## Mermaid diagram

```mermaid
flowchart TD
    Operator[Operator] --> Form[Create or edit activity]
    Form --> Rows[One or more activity_actions rows]
    Rows --> List[Activities table: optional Aktion column]
    Rows --> Controller[iotcontroler loads all action rows]
    Trigger[Trigger matches] --> Conditions{All conditions pass?}
    Controller --> Conditions
    Conditions -->|No| Skip[No action runs]
    Conditions -->|Yes| Execute[Attempt attached actions]
    Execute -->|Action succeeds| Next[Continue with remaining actions]
    Next --> Execute
    Execute -->|Action fails| Stop[Stop remaining actions and log failure]
    Stop --> Failure[Publish short description to MQTT FEHLER]
    Failure --> History[iotfrontend retains up to 10 errors]
    Existing[Existing Fehlermeldung and route errors] --> History
    History --> Pending[Show unacknowledged errors]
    Pending -->|Acknowledge| Acknowledged[Retain entry]
    Acknowledged --> Indicator[Show small reopen indicator]
    Indicator -->|Reopen| Expanded[Display acknowledged error]
    History -->|Clear entry| Removed[Remove entry]
    Removed --> Empty{History empty?}
    Empty -->|Yes| Hidden[Hide indicator]
```

## Goals

- Support one or more actions per activity while preserving the existing
  requirement for at least one action.
- Ensure creating and editing an activity persists and reloads every attached
  action, and the activities table can optionally show all of them.
- After a trigger matches, execute attached actions only if all configured
  conditions pass; do not promise an ordering among actions.
- Stop at the first action failure, log enough context to diagnose it, and
  publish a concise error description on `FEHLER` for frontend display.
- Retain at most 10 error entries in the frontend. Keep entries visible until
  individually acknowledged or cleared; acknowledged entries remain available
  through a small reopen indicator.
- Merge controller errors and existing frontend error notifications into one
  shared history and reuse the existing banner/history dialog across pages.
- Preserve existing activity/history behavior except where needed to avoid
  treating each action as a separate activity activation.

## Implementation Steps

| Step | Change | Dependencies |
|---|---|---|
| 1 | In `iotfrontend`, render all saved action rows in the shared create/edit form, support adding/removing action rows, validate one or more submitted actions, and persist the full list through `database.save_activity()`. Add route and database-layer tests for create, edit, and reload of multiple actions. | None |
| 2 | Load all related action descriptions for the activities list and add an optional **Aktion** column, filter control, and matching sort index alongside the existing optional **Bedingungen** column. Test populated and empty action lists and optional-column behavior. | None |
| 3 | In `iotcontroler`, load all `activity_actions` records per activity and attempt them after conditions pass. Stop on the first failure; log activity/action context. Record one successful activity only after all actions succeed. Add controller tests. | None |
| 4 | Publish a concise `FEHLER` MQTT notification on first action failure, logging notification failures. Test action and publish failure behavior. | Story US-003 |
| 5 | Subscribe the frontend to `FEHLER` and consolidate it with existing `Fehlermeldung()` notifications and server-rendered error messages in one shared, process-memory history capped at 10 entries. Expose read, acknowledge, and clear operations; preserve existing HTTP status/response contracts. | None; uses the agreed `FEHLER` topic contract |
| 6 | Reuse the existing `templates/top.htm` alert and history dialog as the single error UI. Move or factor it into the shared page shell, replace its client-only 20-entry queue with the shared 10-entry history, and make it available across frontend pages. | Story US-005 |

## Relevant Files

### `iotfrontend` (current workspace)

- [Planning architecture](ARCHITECTURE.md) and [product overview](PRODUCT.md):
  cross-repository system context and user-facing behavior for this feature.
- [`database.py`](../database.py): `get_activities()`,
  `get_activity_details()`, and `save_activity()` read and write related
  action rows.
- [`routes_actions.py`](../routes_actions.py): `/actions`,
  `/action/<action_id>`, and `save_activity()` serve the list and shared
  create/edit form.
- [`templates/actions.htm`](../templates/actions.htm): activities table and
  existing optional **Bedingungen** column.
- [`templates/action.htm`](../templates/action.htm): action-row macro and
  create/edit form; currently renders only the first saved action.
- [`static/action-form.js`](../static/action-form.js): typed form validation
  and row-management behavior to extend for action rows.
- [`mqtt_handler.py`](../mqtt_handler.py): MQTT subscriptions and message
  callback; currently subscribes to solar topics and has no `FEHLER` handling.
- [`templates/top.htm`](../templates/top.htm): existing `Fehlermeldung()`
  function, transient alert, and browser-local 20-entry history dialog.
- [`templates/site_page.htm`](../templates/site_page.htm): common page shell
  where the shared error presentation can be included.
- [`static/heizung.js`](../static/heizung.js): existing caller of
  `Fehlermeldung()` when heating status retrieval fails.
- [`routes_web.py`](../routes_web.py), [`routes_actions.py`](../routes_actions.py),
  and [`routes_status.py`](../routes_status.py): current server-side error
  handling; route modules contain standalone `_error_response()` HTML helpers.
- [`routes_status.py`](../routes_status.py): existing status-route pattern for
  exposing MQTT-held state to the UI; extend with error-history operations or
  add the corresponding activity routes.
- [`templates/actions.htm`](../templates/actions.htm): activity list where the
  shared page-level error presentation must remain available.
- [`tests/test_activity_form_routes.py`](../tests/test_activity_form_routes.py):
  route, list-table, and validation tests; currently asserts multiple actions
  are rejected.
- [`tests/test_activity_history.py`](../tests/test_activity_history.py):
  activity history coverage relevant to preserving counting semantics.
- [`tests/test_mqtt_handler.py`](../tests/test_mqtt_handler.py): frontend MQTT
  callback and subscription tests.
- [`tests/test_heating_status.py`](../tests/test_heating_status.py): existing
  heating-status and form-response coverage to preserve while consolidating
  error presentation.

### Separate `iotcontroler` repository

- [`../../iotcontroler/controler.py`](../../iotcontroler/controler.py):
  `load_activities()`, `run_activity()`, and `do_action()` currently load and
  dispatch one action per activity.
- [`../../iotcontroler/tests/test_controller_actions.py`](../../iotcontroler/tests/test_controller_actions.py):
  action dispatch tests to extend for multi-action execution and failure.
- [`../../iotcontroler/README.md`](../../iotcontroler/README.md): describes the
  trigger/condition/action processing flow.

No schema definition for `activity_actions` was found in the inspected
frontend repository. The plan relies on its existing `id`, `typ`, `arg1`, and
`arg2` usage and must confirm ordering/index details in the controller
repository and deployed database before implementation.

## Verification

- Frontend focused tests: `pytest tests/test_activity_form_routes.py tests/test_activity_history.py tests/test_mqtt_handler.py`.
- Controller focused tests, run from the separate repository:
  `pytest tests/test_controller_actions.py`.
- Run each repository's full existing test suite after the focused tests.
- Manually create and edit an activity with multiple actions; confirm all rows
  persist and reload, and the optional list column shows every action.
- Manually trigger an activity whose conditions pass and confirm all attached
  actions are attempted. Cause one action to fail and confirm later actions do
  not run, diagnostic logs are emitted, `FEHLER` carries a short description,
  and the frontend displays it.
- Send more than 10 error messages; verify oldest-entry eviction, acknowledge
  and reopen an entry, clear entries individually, and confirm the indicator
  disappears when history is empty.
- Trigger an existing `Fehlermeldung()` source and a server-rendered route
  error; confirm both use the same history/banner/dialog as an MQTT `FEHLER`
  message, with existing HTTP response status behavior preserved.
- Confirm failed conditions still prevent all actions and that a single-action
  activity continues to work.

## Decisions

- **Confirmed:** An activity must retain at least one action.
- **Confirmed:** No guaranteed execution order is required for multiple
  actions; do not promise or test a particular order.
- **Confirmed:** Stop action execution at the first action failure.
- **Confirmed:** On failure, emit sufficient controller logs and publish a
  short error description to MQTT topic `FEHLER` for frontend display.
- **Confirmed:** Keep at most 10 error entries. Show each error until it is
  individually acknowledged or cleared. Acknowledgement retains the entry and
  provides a small indicator that can reopen/display it; clearing removes it.
  Hide the indicator when the history is empty.
- **Confirmed:** Error history is shared in frontend process memory and resets
  when the frontend restarts. When a new entry exceeds the 10-entry limit, the
  oldest entry is removed; history is not durable or per-user.
- **Confirmed:** Integrate `FEHLER` history with existing frontend error
  messaging and reuse a single shared banner/history dialog rather than adding
  a separate activity-page error UI.
- **Confirmed:** Record activity history and increment the activity counter
  once only after all attached actions succeed; do not record a partial failure
  as a successful activity.
- No migration is currently planned; verify the deployed schema supports
  multiple rows per activity and that each row remains addressable.

## User Stories

- [US-001 - Create and edit multiple activity actions](001-multiple-activity-actions/US-001-multiple-action-form.md)
- [US-002 - Show actions in the activities table](001-multiple-activity-actions/US-002-show-actions-in-activities-table.md)
- [US-003 - Execute all actions for a triggered activity](001-multiple-activity-actions/US-003-execute-multiple-actions.md)
- [US-004 - Publish action failures to MQTT](001-multiple-activity-actions/US-004-publish-action-failures.md)
- [US-005 - Unify frontend error sources in shared history](001-multiple-activity-actions/US-005-retain-error-history.md)
- [US-006 - Reuse the shared error UI across the frontend](001-multiple-activity-actions/US-006-display-and-acknowledge-errors.md)
