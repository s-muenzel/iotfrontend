# Product Overview

## Purpose

The IoT system lets a home automation operator configure activities that react
to MQTT or time triggers and configured conditions. Extending an activity to
support multiple actions allows one matching rule to initiate several
configured operations. The frontend manages those actions and presents
controller failures alongside existing frontend errors in one bounded,
acknowledgeable error history.

## Personas

| Persona | Needs and goals |
|---|---|
| Home automation operator | Configure activity rules, see their actions, and understand when an action fails. |

## Mermaid feature overview

```mermaid
flowchart TD
    Manage[Create/edit activities] --> Actions[One or more attached actions]
    Actions --> Table[Optional actions column]
    Actions --> Controller[Controller executes actions after conditions pass]
    Controller -->|First failure| Logs[Diagnostic logs]
    Controller -->|First failure| Error[MQTT FEHLER message]
    Error --> History[Shared frontend history: up to 10]
    Existing[Existing Fehlermeldung notifications] --> History
    History -->|Unacknowledged| Display[Visible error]
    History -->|Acknowledged| Indicator[Small reopen indicator]
    History -->|Cleared| Removed[Entry removed]
```

## Key Workflows

- An operator creates or edits an activity and configures at least one action.
- The operator can optionally reveal the **Aktion** column on the activity list
  to see all actions attached to each activity.
- The controller evaluates an activity's trigger and conditions, then attempts
  its actions. No execution order is guaranteed; the first failure stops the
  remaining actions.
- On failure, the controller logs diagnostic information and publishes a short
  description to `FEHLER`. The frontend retains up to 10 entries, shows
  unacknowledged errors in the existing shared banner/dialog and keeps
  acknowledged entries available behind its small indicator. Existing frontend
  notifications use the same history and presentation. Entries can be
  individually cleared; the indicator is hidden when the history is empty.

## Non-functional Requirements

- Existing single-action activities and failed-condition behavior remain
  functional.
- Failure diagnostics must be sufficient to identify the activity/action and
  failure; the MQTT payload remains a short display-safe description.
- Action ordering is unspecified. The controller must not claim ordered
  execution.
- Error history is capped at 10 entries, shared in frontend process memory, and
  resets on frontend restart. When the history is full, a new entry evicts the
  oldest.
- Existing frontend notifications and controller errors share one history and
  one display; the dashboard's existing browser-local 20-entry list is replaced.

## Out of Scope

- Guaranteeing an action order or continuing after the first action failure.
- Persisting error history across frontend restarts or adding per-user
  histories.
- Changing action type semantics or adding new action types.
- Database migration, unless schema inspection shows it is necessary to support
  multiple `activity_actions` rows per activity.
