# Security

## Authentication and authorization

The repository does not implement user login, Flask session authorization,
CSRF middleware, API keys, or role-based access. All Flask routes are exposed
as implemented when the server is reachable.

No TLS termination or reverse proxy configuration is present. The Flask
development server listens on plain HTTP port 80.

## Secrets

- `db.cnf` contains the database username and password and is an application
  runtime file.
- `mq.cnf` contains broker address/port, with no credentials in the current
  implementation.

Do not publish real credentials or rotate credentials in documentation.
Keep runtime credentials outside source control where practical.

## Exposed interfaces

The application is network-exposed on port 80. Status, activity management,
and heating setpoint routes do not enforce application authorization.
MQTT publishes include heating setpoints and activity reload commands.

## Data handling

Error messages are kept in a bounded process-memory list of ten entries.
They include messages received from MQTT and application errors. They are
not persisted by this repository.

The heating and weather values are read from MariaDB. Some network checks
process device IP/MAC values from database, DHCP, and DNS sources.

## Security-relevant dependencies

The application uses PyYAML, mysql-connector-python, paho-mqtt, tzdata,
and Flask. Dependency versions are not pinned in `requirements.txt`.
No automated dependency audit configuration is present.

## Recommendations that are not established requirements

- Add authentication/authorization before exposing management routes beyond a
  trusted private network.
- Move credentials to an environment-specific secret store or protected
  mounted files.
- Terminate TLS at a reverse proxy if the service is reachable outside the LAN.

No regulatory or compliance posture is established by repository evidence.
