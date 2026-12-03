# Testing

## Framework

Tests are Python `unittest.TestCase` classes collected by pytest.
Dependencies such as pytest, unittest.mock, Flask test clients, and Jinja
rendering are used; pytest itself is not declared in `requirements.txt`.

```powershell
python -m pytest --collect-only -q
python -m pytest -q
```

## Structure

| File | Coverage |
| --- | --- |
| `tests/test_action_form.py` | Validation, tag bits, DST/date conversion, action/condition schemas, including garage status and duration arguments. |
| `tests/test_activity_form_routes.py` | Activity CRUD forms and route/database behavior, including garage condition rendering and persistence. |
| `tests/test_activity_history.py` | History SQL and rendering. |
| `tests/test_heating_status.py` | Heating database reads and setpoint routes. |
| `tests/test_mqtt_handler.py` | MQTT publishing, initialization, and error history. |
| `tests/test_navigation.py` | Shared template/navigation behavior. |

## Mocking conventions

- Patch database methods and Flask template rendering with `unittest.mock`.
- Use `MagicMock` cursors and connections for SQL checks.
- Use Flask `test_client` for route behavior.
- Patch MQTT clients and publish methods for network isolation.
- Reset `routes_web._get_heating_rooms` cache and process error history in
  relevant test setup/teardown.

## Coverage mechanisms

No coverage configuration or coverage package is declared. There is no
documented coverage threshold.

## Behavioral change requirements

- Activity validation or persistence: update `test_action_form.py` and
  `test_activity_form_routes.py`.
- Heating or status routes: update `test_heating_status.py`.
- MQTT: update `test_mqtt_handler.py`.
- Shared navigation/templates: update `test_navigation.py`.
