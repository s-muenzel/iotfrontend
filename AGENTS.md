# AGENTS.md

## Source of truth

The parent [Iot_Zentrale repository](../README.md) is the single source of truth
for cross-service architecture, database contracts, shared data definitions,
MQTT/interfaces, and system-wide decisions. Follow its [agent
guidance](../AGENTS.md) and canonical documents. This file describes frontend
implementation details only and does not override shared contracts. Propose
shared contract changes in Iot_Zentrale first, then coordinate implementation
updates here and in affected services.

## Repository orientation

- `app.py`: create Flask app, register blueprints, initialize/stop MQTT.
- `routes_web.py`: dashboard, network-device, history, heating routes.
- `routes_status.py`: error and status JSON routes.
- `routes_actions.py`: activity/rule UI and CRUD routes.
- `database.py`: all durable SQL and MariaDB connection handling.
- `mqtt_handler.py`: MQTT client, solar cache, published commands, and process
  error history.
- `action_form.py`: activity form schema and validation.
- `check_types.py`: condition ranges and tag masks.
- `templates/`: Jinja HTML. Dashboard sections are in `templates/partials/`.
- `static/`: browser CSS/JavaScript.
- `tests/`: pytest-collected unittest tests.

## Architecture rules

- Keep SQL in `database.py`; do not add SQL to route handlers.
- Preserve Flask blueprint names and route paths unless the change explicitly
  updates UI/clients.
- Preserve database table names and MQTT topic/payload contracts unless the
  external producer/consumer is updated at the same time.
- Do not introduce authentication assumptions: the repository has none.
- Keep process-local caches clearly separated: MQTT solar values and error
  history are not durable stores.

## Implementation conventions

- Use Flask blueprints and `test_client` for routes.
- Use `database.py` functions and close cursors/connections in `finally`.
- Use explicit validation in `action_form.py` before database writes.
- Keep action/condition/trigger names synchronized with
  `action_form.py`, `check_types.py`, and external controller registries.
- Use `logging` rather than printing.
- MQTT publishes must call `mqtt_handler.publish_message` and report failures
  through existing route error handling.
- Date triggers are Europe/Berlin local wall time and are stored as seconds
  from 2000-01-01 UTC. Reuse `action_form.py` conversion helpers.
- Heating values in `fritz_values` are tenths of a degree; convert in
  `database.py`.

## Testing requirements

Normally add or update tests for:

- route behavior: `tests/test_activity_form_routes.py`,
  `tests/test_heating_status.py`, or `tests/test_navigation.py`;
- validation/time/DST/tag rules: `tests/test_action_form.py`;
- MQTT behavior: `tests/test_mqtt_handler.py`;
- history behavior: `tests/test_activity_history.py`;
- templates/shared navigation: `tests/test_navigation.py`.

Use `MagicMock`, patch database/MQTT dependencies, and avoid live brokers,
databases, or LAN devices in unit tests.

## Validation

Run before completion:

```powershell
python -m pytest -q
python -m unittest discover -s tests -p "test_*.py"
```

There is no configured lint, formatter, type check, coverage, or build command.
Do not report those checks as passing.

## Change constraints

- Public route paths, form field names, and JSON keys may be browser or
  external-client contracts.
- Database migrations/schema changes are not represented in this repository;
  verify them separately before deployment.
- `db.cnf` and `mq.cnf` may contain secrets. Never commit real credentials.
- MQTT topics and payloads are external integration contracts.
- Network IPs and hostnames in `routes_status.py` and `netzwerk.py` are
  environment-specific.

## Reference implementations

- Dashboard route: `routes_web.py`
- Status route/JSON: `routes_status.py`
- Activity route: `routes_actions.py`
- Database query pattern: `database.py`
- MQTT publish/acknowledge pattern: `mqtt_handler.py`
- Validation/DST implementation: `action_form.py`
- Form route tests: `tests/test_activity_form_routes.py`
- MQTT tests: `tests/test_mqtt_handler.py`
- Shared template tests: `tests/test_navigation.py`
