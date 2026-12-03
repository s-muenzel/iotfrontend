# Domain model

## Terminology

| Term | Repository meaning |
| --- | --- |
| Device | Network/MQTT entity stored in `device`, with IP, MAC, MQTT name, status, and timestamp. |
| Activity / action / Regel | A database-backed automation rule with one trigger, one or more actions, and conditions. |
| Trigger | Event or time condition that starts consideration of an activity. |
| Condition | Additional constraint that must match before actions are applied. |
| Action | Operation to issue, such as MQTT, FRITZ, or HTTP. |
| Heating room | A room found in recent `fritz_values` rows with `ist` or `soll` values. |

## Core relationships

An activity has one trigger row in `activity_trigger`, one or more rows in
`activity_actions`, and one or more rows in `activity_conditions`. The
database functions join these by activity ID. Devices may be assigned to an
activity through the `device` table.

```mermaid
erDiagram
    ACTIVITIES ||--o| ACTIVITY_TRIGGER : trigger
    ACTIVITIES ||--|{ ACTIVITY_ACTIONS : actions
    ACTIVITIES ||--|{ ACTIVITY_CONDITIONS : conditions
    ACTIVITIES }o--o| DEVICE : assigned_device
```

## Trigger types

- `mqtt`: Matches a configured topic.
- `time`: Daily wall-time seconds; at least one trigger value is accepted,
  with midnight-crossing ranges possible.
- `date`: A local Europe/Berlin date-time range stored as integer seconds from
  2000-01-01 UTC. Nonexistent spring-DST times are rejected; autumn ambiguity
  resolves to the earlier occurrence.

## Condition types

Supported condition names are defined in `action_form.py` and mirrored by
`check_types.py`:
`tag`, `zeit`, `hell`, `temp`, `heizung_ist`, `heizung_soll`,
`rollo_pos`, `rollo_mode`, `rollo_last_move`, `garage_status`, and
`garage_last_move`.

Tag conditions use a 10-bit mask for weekdays, qualifiers, and public-holiday
state. Numeric ranges are inclusive. See `Check_Types.md` for the condition
range summary, and `check_types.py` as executable source.

`garage_status` uses a single selection: **Offen** stores `0`, and **Zu**
stores `1`. `garage_last_move` uses the same duration bounds as
`rollo_last_move`, in seconds since the latest garage status change.

## Action types

Supported action types are `mqtt`, `fritz`, and `http`. Exact external
interpretation belongs to the external automation controller; this frontend
validates that names are in the supported registry and persists arguments.

## Activity state

The `activ` field controls whether an activity is enabled. The toggle route
updates it and requests a reload from the MQTT-connected controller.
Successful applied rules are read from the `Aktivitaeten` view for the history
page.

## Heating

Heating readings use tenths of a degree in `fritz_values` and are converted
by `database.py` to degrees Celsius. The UI accepts target 0 (interpreted as
off) or 8–28 °C, rounded to 0.5 °C. It publishes the target on
`Aktor/Fritz////<room>` and does not update `fritz_values` itself.

## Confirmed invariants

- Saving a rule requires exactly one trigger and at least one action and
  condition.
- Activity and tag/category values are checked against explicit Python sets.
- Date trigger bounds are normalized in Europe/Berlin and ordered after
  conversion.
- Tag conditions store their selection in arg1 and require arg2 to be 0.
- Error history retains at most ten process-local entries.

## Uncertain or external domain facts

- The exact semantics of `mqtt`, `fritz`, and `http` action arguments are
  implemented outside this repository.
- The source and update mechanism for `fritz_values`, `mqtt_msgs`, and
  `env_values` are not present here.
- Public-holiday and weekday evaluation is attributed to the external
  controller, but the holiday API/source is not determined.
