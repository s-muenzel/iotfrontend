# IoT Zentrale Frontend

Flask web frontend for the home's IoT devices and services. The application
shows weather and device status, controls roller shutters and lights, displays
solar power and heating information, and provides activity management.

## Dashboard

The home page (`/`) contains the Wetter, Rollos, Garage, Leuchten, Wasser,
Heizung, and Strom sections. Its navigation links scroll to each section.
Dashboard markup is in `templates/top.htm`, with section content organized as
Jinja partials in `templates/partials/`.

Status requests are only polled while their section is visible:

- Rollos, Garage, Leuchten, and Strom: every 10 seconds.
- Heizung: immediately when first visible, then every 5 minutes.

Heizung readings use the FRITZ!Box Smart Home API. The cached FRITZ!Box session
is reused and logged out after 15 minutes without a request. Heating setpoints
can be set in 0.5 degree increments from 8 to 28 degrees C.

## Other pages

- `/iot.htm` lists network devices.
- `/actions` lists configured automation rules; related routes manage them.
- Activity triggers can use MQTT topics, daily times, or date/time bounds.
  Date triggers are entered as Europe/Berlin local wall time with minute
  precision and are stored as integer seconds from the UTC 2000-01-01 epoch.
  Nonexistent local times during the spring DST change are rejected; repeated
  local times during the autumn change resolve to the earlier occurrence.
- `/historie.htm` is the placeholder page for the history of successfully
  applied rules.

There are no separate `/strom` or `/heizung` pages. Their content is part of
the home dashboard. The dashboard uses `/status_s` for power data and
`/heizung/status` to retrieve heating readings. Heating setpoints are submitted
to `/heizung/sollwert`.

## Configuration

The application reads configuration from `db.cnf`, `mq.cnf`, and `fritz.cnf`.
Keep credentials private and do not commit real passwords.

Example `fritz.cnf`:

```yaml
fritz:
  url: http://fritz.box
  username: your-fritz-user
  password: your-fritz-password
```

## Running

Install the Python dependencies from `requirements.txt`, provide the
configuration files, then run:

```powershell
python -m pip install -r requirements.txt
python app.py
```

The development server listens on port 80. The Docker image installs the same
dependencies and copies the dashboard partials into Flask's
`templates/partials/` directory.
