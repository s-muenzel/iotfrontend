# Development

## Prerequisites

- Python 3. No `.python-version`, `pyproject.toml`, or pinned interpreter is
  present.
- `pip`
- MariaDB/MySQL reachable by `db.cnf`
- MQTT broker reachable by `mq.cnf`
- For network checks: container-mounted `/tmp/dhcp/dhcpd-eth0-static.conf`
  and `/tmp/dns/ar14.s-muenzel.de`

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## Local configuration

Runtime configuration is read from working-directory-relative files:

- `db.cnf`: passed to `mysql.connector.connect(option_files="db.cnf")`
- `mq.cnf`: read as YAML by `mqtt_handler.py`

`db.cnf` may contain credentials. Do not add real credentials to Git.
There is no environment-variable override in the implementation.

Network status paths are hard-coded for container mounts:

```text
/tmp/dhcp/dhcpd-eth0-static.conf
/tmp/dns/ar14.s-muenzel.de
```

## Run locally

```powershell
python app.py
```

This starts Flask on `0.0.0.0:80`. WSGI deployments may import `app` from
`app.py`. MQTT initialization also occurs at module import.

## Test

```powershell
python -m pytest -q
python -m unittest discover -s tests -p "test_*.py"
```

The repository test modules use `unittest.TestCase`; pytest is currently used
as the collection/runner path. Before considering changes complete, run pytest.

## Formatting and static analysis

No formatter, linter, type checker, or type-check configuration is declared.
The repository has no `Makefile`, `pyproject.toml`, `tox.ini`, or CI workflow.
Use the style of the neighboring module and keep SQL in `database.py`.

## Common workflows

### Add or change an activity field

1. Update validation or schemas in `action_form.py`.
2. Update persistence and reads in `database.py`.
3. Update route handling in `routes_actions.py`.
4. Update `templates/action.htm` and `static/action-form.js` if form behavior
   or controls change.
5. Add route/form tests and update validation tests.

### Add a status endpoint

1. Add or update a route in `routes_status.py`.
2. Use `mqtt_handler.py`, `database.py`, or direct HTTP calls according to the
   existing source of the status.
3. Update the dashboard template/JavaScript only as needed.
4. Add Flask `test_client` coverage.

### Change dashboard layout

- Shared document structure: `templates/base.htm`
- Shared management layout: `templates/site_page.htm`
- Dashboard and sections: `templates/top.htm` and `templates/partials/*.htm`
- Shared behavior: `static/site.js`
- Section behavior: matching `static/*.js` files

## Debugging

Logging is configured in `app.py` at DEBUG level. `werkzeug` is WARNING and
`mysql.connector` is INFO. MQTT Paho logging is scoped to WARNING. The runtime
error history is available through `GET /errors` and visible in the UI.
