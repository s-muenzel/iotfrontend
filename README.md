# IoT Zentrale Frontend

Flask web application for monitoring and managing a home IoT installation.
It displays weather and cistern data, device status, roller shutters, garage
and light state, heating readings, and solar/house power. It also manages
database-backed automation activities.

## Technology

- Python 3, Flask and Jinja2
- MariaDB/MySQL through `mysql-connector-python`
- MQTT through `paho-mqtt`
- HTTP device endpoints
- Docker for deployment

## Main capabilities

- Dashboard at `/` with weather, shutters, garage, lights, cistern, heating,
  and power sections.
- IoT device and network consistency view at `/iot.htm`.
- Activity create/edit/toggle/delete pages at `/actions` and `/action/<id>`.
- JSON status and error-history endpoints.
- MQTT and database-backed automation configuration.

## Prerequisites

- Python 3. A repository-specific minimum/maximum Python version is not
  declared.
- Access to the configured MariaDB database and MQTT broker.
- Network access to the configured Shelly-style HTTP devices.
- Privileged port 80 if running `python app.py` directly.

## Configuration

Copy or create these files locally:

- `db.cnf`: MariaDB option file. The application selects database `iot`.
- `mq.cnf`: MQTT broker host and port.

The repository currently contains `db.cnf` and `mq.cnf`; keep real credentials
out of source control. `db.cnf` uses a `[client]` section, for example:

```ini
[client]
user=iot
password=<password>
host=192.168.2.41
port=3306
```

`mq.cnf` is YAML:

```yaml
mqtt:
  mqttserver: broker.example
  mqttport: 1883
```

## Setup and run

```powershell
python -m pip install -r requirements.txt
python app.py
```

The development server listens on `0.0.0.0:80`. The application also exposes
the Flask `app` object for WSGI-capable servers.

## Tests

```powershell
python -m pytest -q
```

The suite uses `unittest`-style tests under `tests/` and pytest collection.
See [Testing](docs/testing.md) for test organization and commands.

## Repository structure

- `app.py`: Flask application factory and MQTT lifecycle.
- `routes_*.py`: Web and JSON route blueprints.
- `database.py`: MariaDB queries and persistence.
- `mqtt_handler.py`: MQTT client, solar state, and in-process error history.
- `action_form.py`: Activity trigger/action/condition validation.
- `check_types.py`: Shared condition ranges and tag bit values.
- `netzwerk.py`: DHCP/DNS consistency checks.
- `templates/`: Jinja pages and dashboard partials.
- `static/`: JavaScript, CSS, and icons.
- `tests/`: Unit and Flask route tests.

## Detailed documentation

- [Architecture](docs/architecture.md)
- [Domain model](docs/domain.md)
- [Development](docs/development.md)
- [Testing](docs/testing.md)
- [Interfaces](docs/interfaces.md)
- [Security](docs/security.md)
- [Deployment](docs/deployment.md)

## Shared contracts

Cross-service architecture, database schema, shared data definitions, MQTT
interfaces, and coding guidelines are maintained in the
[Iot_Zentrale contract repository](https://github.com/s-muenzel/Iot_Zentrale).
Update and review shared contracts there before changing their implementation
in this service.
