# Interfaces

## Web and JSON routes

No OpenAPI specification is present. The implemented routes are:

| Route | Method | Interface |
| --- | --- | --- |
| `/` | GET | Dashboard HTML |
| `/iot.htm` | GET | Device/network HTML |
| `/historie.htm` | GET | Applied activity history HTML |
| `/actions` | GET | Activity list HTML |
| `/aktion/add` | GET | Activity creation HTML |
| `/action/<id>` | GET | Activity edit HTML |
| `/save_activity` | POST | Create/update complete activity |
| `/update_activity` | POST | Update activity metadata |
| `/aktion/SchalteUm/<id>` | GET | Toggle activity |
| `/aktiondelete` | GET | Delete activity |
| `/reloadaktions` | GET | Publish external controller reload |
| `/heizung/status` | GET | JSON `{"rooms": ...}` |
| `/heizung/sollwert` | POST | Form fields `room`, `target` |
| `/status_r` | GET | JSON text with roller positions |
| `/status_g` | GET | JSON text garage state |
| `/status_l` | GET | JSON text lamp state |
| `/status_s` | GET | JSON text solar/house power cache |
| `/errors` | GET/POST | Error history collection |
| `/errors/<id>/acknowledge` | POST | Mark error acknowledged |
| `/errors/<id>/clear` | POST | Remove error |
| `/errors/<id>` | DELETE | Remove error |

Legacy route actions such as `/add_condition`, `/submitchange`, and
`/delete_condition` remain in `routes_actions.py`.

## Database interface

The database is MariaDB/MySQL at the host configured in `db.cnf`.
`database.py` is the only source module with application SQL. It reads
device/activity/heating/weather data and writes activity records.
The shared schema baseline is maintained in the
[Iot_Zentrale database contract](https://github.com/s-muenzel/Iot_Zentrale/blob/main/docs/database.md).
This service repository does not maintain a separate migration history.

## MQTT

Broker settings are in `mq.cnf`. MQTT publishes use QoS 1 and wait up to five
seconds for acknowledgment.

| Topic | Direction | Payload |
| --- | --- | --- |
| `Sensor/Solar/////SSs` | Subscribe | Solar power |
| `Sensor/Solar/////SSh` | Subscribe | House power |
| `Sensor/Solar/////SSn` | Subscribe | Grid power |
| `Sensor/Solar/////SGc` | Subscribe | Battery power |
| `Sensor/Solar/////SGs` | Subscribe | State of charge |
| `FEHLER` | Subscribe | Text error history entry |
| `Aktor/Fritz////<room>` | Publish | Heating target or `0` |
| `DB` | Publish | `AKTION` reload signal |

## HTTP device interfaces

- Rollers: `http://rollo-<room>.ar14.s-muenzel.de/roller/0`
- Garage: `http://192.168.2.97/Status`
- Lamp: `http://wz-lampe.ar14.s-muenzel.de/Status`

These endpoints are private/home-network addresses hard-coded in
`routes_status.py`. Response shapes are parsed by JSON field names
(`current_pos`, `Tor`, `An`).
