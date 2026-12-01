# Architecture

## Runtime shape

The project is a small monolithic Flask application. `app.py` creates the Flask
instance, registers three blueprints, initializes the MQTT client at module
load, and starts the Flask development server only under `__main__`.

```mermaid
flowchart LR
    Browser["Browser / Jinja UI"] --> Flask["Flask blueprints"]
    Flask --> DB["database.py / MariaDB"]
    Flask --> MQTT["mqtt_handler.py"]
    MQTT --> Broker["MQTT broker"]
    Flask --> HTTP["Shelly / HTTP devices"]
    Flask --> Network["DHCP and DNS files"]
    Broker --> Flask
```

## Modules

| Module | Responsibility |
| --- | --- |
| `app.py` | Application creation, blueprint registration, MQTT startup/shutdown. |
| `routes_web.py` | Dashboard, device page, history, heating status/setpoint routes. |
| `routes_status.py` | Error history and device/power JSON status routes. |
| `routes_actions.py` | Activity and rule CRUD and reload requests. |
| `database.py` | MariaDB connection and all application SQL. |
| `mqtt_handler.py` | MQTT connection, subscriptions, published commands, solar state, error history. |
| `action_form.py` | Trigger/action/condition schemas and input validation. |
| `check_types.py` | Shared condition ranges and tag bit assignments. |
| `netzwerk.py` | DHCP and DNS consistency checks for the device view. |

## Data flow

Browser requests enter a blueprint and normally call `database.py`,
`mqtt_handler.py`, or a direct HTTP device request. Jinja templates render
HTML; status routes return JSON/text.

- Weather and heating: read by the backend from MariaDB. Heating setpoints are
  validated by the frontend and published through MQTT; stored readings are
  queried from `fritz_values`.
- Device status: HTTP calls to roller, garage, and lamp endpoints are made
  synchronously by `/status_r`, `/status_g`, and `/status_l`.
- Solar status: `/status_s` reads process-local `_solar_data` populated from
  MQTT topics.
- Activities: SQL tables hold activities, triggers, actions, and conditions.
  Saving or toggling an activity optionally publishes `DB=AKTION` for an
  external activity controller to reload its configuration.

## Persistence and external state

MariaDB is the primary durable store. SQL is centralized in `database.py`.
Important tables and views referenced by code include `device`,
`activities`, `activity_trigger`, `activity_actions`,
`activity_conditions`, `mqtt_msgs`, `env_values`, `fritz_values`,
and `Aktivitaeten`. The shared schema baseline and migration policy are
maintained in the
[Iot_Zentrale database contract](https://github.com/s-muenzel/Iot_Zentrale/blob/main/docs/database.md);
this service repository does not define local migration scripts or maintain a
separate migration history.

The MQTT solar cache and error history are process-local. Restarting the
worker loses those values. The heating room cache is process-local for the
life of the Flask process through `lru_cache`.

## Architectural constraints

- Route handlers should use `database.py` for durable data operations rather
  than executing SQL elsewhere.
- Input and controller registry values should remain consistent across
  `action_form.py`, `check_types.py`, and the external controller. There is no
  shared package or schema in this repository.
- Public route names, MQTT topics, and database table names are integration
  contracts with external services.
- Docker must copy all modules, templates, static assets, and required runtime
  configuration referenced by the application.

## Observed architectural decisions

### Monolithic Flask module structure

- **Observation:** Flask routes are separated into blueprints but share
  modules and process-local state.
- **Evidence:** `app.py`, `routes_*.py`, `mqtt_handler.py`, `database.py`.
- **Unknown rationale:** No ADR or migration rationale is documented.

### Database-authoritative activity rules

- **Observation:** Activities and their trigger/action/condition rows are
  persisted in MariaDB and reloaded to an external controller through MQTT.
- **Evidence:** `routes_actions.py`, `database.py`, `mqtt_handler.reload_actions`.
- **Unknown rationale:** No ADR describes ownership or synchronization.
