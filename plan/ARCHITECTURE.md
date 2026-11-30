# System Architecture

## System Overview
The IoT Zentrale frontend is a Flask application that manages activity rules and reads/writes their records in MariaDB. The separate `iotcontroler` process loads active rules from that database, listens for MQTT messages, and checks time-based triggers once per minute.

## Mermaid C4 diagram
```mermaid
C4Context
  title IoT Zentrale context
  Person(user, "Home user", "Views device status and manages activity rules")
  System(frontend, "iotfrontend", "Flask dashboard and activity management")
  System(controller, "iotcontroler", "Evaluates activity triggers and runs actions")
  SystemDb(database, "MariaDB", "Stores activities, triggers, conditions, and actions")
  System_Ext(mqtt, "MQTT broker", "Carries device messages and controller actions")
  Rel(user, frontend, "Uses")
  Rel(frontend, database, "Reads and writes activity records")
  Rel(controller, database, "Loads active activity records")
  Rel(controller, mqtt, "Receives trigger messages and sends actions")
```

## Components
| Component | Responsibility | Relevant files |
|---|---|---|
| Frontend | Dashboard and activity rule management | `../app.py`, `../routes_actions.py`, `../database.py` |
| Activity form | Renders and validates trigger, condition, and action inputs | `../action_form.py`, `../templates/action.htm`, `../static/action-form.js` |
| Controller | Loads active rules and evaluates MQTT/time triggers | `../../iotcontroler/controler.py` |
| MariaDB | Persists activity trigger fields including `typ`, `topic`, `min`, and `max` | `../database.py`, controller database queries |
| MQTT | Transports trigger messages and controller actions | `../mqtt_handler.py`, `../../iotcontroler/controler.py` |

## Data Flow
Activity records are entered in the frontend and persisted to MariaDB. The controller loads active rules from `activity_trigger`; MQTT triggers are checked on incoming messages, while time triggers are checked once per minute. A date trigger will use the same record flow, with its bounds represented as seconds since the UTC epoch 2000-01-01 00:00:00Z and interpreted as an inclusive window.

## Key Decisions
- Current behavior: the controller checks existing `time` triggers once per minute.
- Planned date-trigger behavior: interpret entered values in `Europe/Berlin`, persist absolute seconds from UTC 2000-01-01 00:00:00Z, and evaluate the inclusive window at the existing cadence.
- Reject nonexistent local date/time values and resolve ambiguous daylight-saving transition values to their earliest occurrence.
- The database ENUM already supports the `date` trigger type; this feature requires no schema migration.

## Constraints
- `activity_trigger.topic` is not used by a date trigger.
- The frontend and controller are separate repositories under the same workspace parent.
- Controller timezone configuration currently sets `Europe/Berlin`.
