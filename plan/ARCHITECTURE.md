# System Architecture

## System Overview

The IoT system is split across repositories. `iotfrontend` is a Flask
application with database, MQTT, and UI modules. It lists and edits activities
and related trigger, condition, and action rows in MariaDB, and subscribes to
MQTT topics for UI state and controller errors. Existing frontend notifications
and controller failures use one shared error history and presentation across
pages. The adjacent
`iotcontroler` process loads enabled activities, evaluates MQTT/time triggers
and conditions, and sends configured actions. The repositories are separate
and must be built and tested separately.

## Mermaid C4 diagram

```mermaid
C4Context
    title IoT activity management and execution context
    Person(operator, "Home automation operator", "Manages activity rules")
    System(frontend, "iotfrontend", "Lists and edits activities; displays controller errors")
    System(controller, "iotcontroler", "Evaluates triggers and conditions; executes actions")
    System_Ext(database, "MariaDB", "Stores activities and related action, trigger, and condition rows")
    System_Ext(broker, "MQTT broker", "Carries triggers, device commands, and FEHLER notifications")
    Rel(operator, frontend, "Creates, edits, and views activities")
    Rel(frontend, database, "Reads and writes activity records")
    Rel(controller, database, "Loads activities and records activity history")
    Rel(controller, broker, "Receives triggers; publishes actions and failure notices")
    Rel(frontend, broker, "Subscribes to UI state and FEHLER")
```

## Components

| Component | Responsibility | Relevant files |
|---|---|---|
| Activity UI and routes | Render activity list and create/edit forms | `routes_actions.py`, `templates/actions.htm`, `templates/action.htm` |
| Frontend database layer | Read activity detail/list data and save related rows | `database.py` |
| Frontend MQTT/status | Subscribe to MQTT topics, collect error sources, and expose shared state to routes | `mqtt_handler.py`, `routes_status.py`, `routes_web.py` |
| Shared error presentation | Display transient notices and retained history consistently across pages | `templates/top.htm`, `templates/site_page.htm`, `static/heizung.js` |
| Activity controller | Load activities, evaluate triggers/conditions, dispatch actions | `../iotcontroler/controler.py` |
| Relational storage | Store activity data and related rows | `activity_actions`, `activity_conditions`, `activity_trigger` tables |
| Message broker | Deliver trigger/device messages and `FEHLER` notices | MQTT broker |

## Data Flow

1. The operator creates or edits an activity in `iotfrontend`.
2. The frontend stores the activity and its related action rows in MariaDB.
3. `iotcontroler` loads enabled activities and their action rows.
4. A matching trigger causes the controller to evaluate all configured
   conditions. If they pass, it attempts attached actions; on first failure it
   stops, logs diagnostic context, and publishes a short `FEHLER` message.
5. The frontend collects `FEHLER` messages and existing `Fehlermeldung()`
   notifications into one shared history of up to 10 entries. The shared banner
   and history dialog display unacknowledged errors and allow acknowledgement,
   reopening, or clearing. The indicator is hidden when history is empty.

## Key Decisions

- The frontend and controller are separate repositories and deployable
  components.
- The activity relationship is represented by rows in `activity_actions`;
  current code reads/writes `id`, `typ`, `arg1`, and `arg2`.
- Activities require at least one action. Multiple-action ordering is not
  guaranteed. Execution stops at the first failure.
- Activity history and its counter are updated once after all actions succeed;
  partial failures are not counted as successful activity runs.
- Error history is limited to 10 entries; acknowledged entries remain until
  individually cleared. It is shared in frontend process memory and resets on
  frontend restart; a new entry evicts the oldest when the limit is exceeded.
- The dashboard currently has a client-local error list and banner; the feature
  replaces that duplicate state with the shared history and reuses the same
  presentation across pages.

## Constraints

- No schema definition was found in the inspected frontend workspace; deployed
  database constraints and indexes must be confirmed.
- Frontend and controller tests run in different repositories.
- `FEHLER` has no current subscriber. Existing dashboard errors use
  `templates/top.htm`, while several route modules return standalone
  `_error_response()` HTML; the feature consolidates these paths without
  changing their response contracts.
- Error history is not persisted across frontend restarts.
