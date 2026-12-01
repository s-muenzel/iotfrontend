# Deployment

## Container

The repository provides a Docker deployment based on `python:3-slim`.
The image creates a virtual environment, installs `requirements.txt`, copies
Python modules and required templates/static assets, exposes TCP port 80, and
runs `python app.py`.

The Dockerfile copies `db.cnf` and `mq.cnf` into `/app`.

## Synology deployment script

`Make_New_Docker.sh` is a Synology-specific Bash script. It:

- Parses `--log` to optionally follow container logs.
- Derives the image/container name from the current directory.
- Stops and removes an existing container.
- Reads the container run arguments from the Dockerfile comment
  `##run_cmd_arg##`.
- Builds the image.
- Runs it with `--restart unless-stopped`.

Example Dockerfile run arguments publish `8808:80` and mount local DHCP/DNS
configuration files read-only:

```text
--publish 8808:80
-v /etc/dhcpd:/tmp/dhcp:ro
-v /volume1/@appstore/DNSServer/named/etc/zone/master:/tmp/dns:ro
```

Run the script only on the intended Synology host:

```sh
sudo sh ./Make_New_Docker.sh --log
```

The script uses `sudo synowebapi` and may therefore require Synology-specific
tools and privileges.

## Runtime dependencies

- MariaDB/MySQL: database `iot`
- MQTT broker
- LAN HTTP endpoints for shutters, garage, and lights
- DHCP and DNS files for `/iot.htm` network checks
- Container network access to all private endpoints

## Configuration

`db.cnf` and `mq.cnf` must be present in the build context and protected with
appropriate host permissions. Configuration is baked into the Docker image
through the Dockerfile; the script does not generate or inject secrets.

## CI/CD

No `.github/workflows`, CI configuration, or release pipeline is present.
Container build/deployment is manual through `Make_New_Docker.sh`.

## Update and rollback

The script removes/recreates the container after building. A prior container
or image is not automatically retained or rolled back. The Dockerfile does not
include a healthcheck, migration step, or startup readiness check.
