# Product Overview

## Purpose
IoT Zentrale provides a local dashboard for home-device status and a way to manage automation activities. This feature adds date-bounded activity scheduling alongside the existing MQTT and time trigger types.

## Personas
| Persona | Needs and goals |
|---|---|
| Home user | View device status and configure activities that react to messages or scheduled times. |

## Mermaid feature overview
```mermaid
flowchart TD
  Product[IoT Zentrale]
  Product --> Dashboard[Device status dashboard]
  Product --> Activities[Activity management]
  Activities --> MQTT[MQTT trigger]
  Activities --> Time[Daily time trigger]
  Activities --> Date[Date/time window trigger]
  Date --> Bounds[Europe/Berlin min/max]
  Bounds --> Epoch[Seconds since UTC 2000-01-01]
```

## Key Workflows
- A user opens activity management, creates or edits an activity, selects its trigger type, and saves the rule.
- With a date trigger, the user supplies minimum and maximum local date/time values; the controller checks the inclusive window once per minute.

## Non-functional Requirements
- Preserve existing MQTT and daily time trigger behavior.
- Store date bounds as seconds since UTC 2000-01-01 00:00:00Z.
- Interpret date/time inputs using `Europe/Berlin`.
- Reject nonexistent local values and interpret ambiguous local values as their earliest occurrence.
- The existing controller evaluates scheduled triggers once per minute.

## Out of Scope
- Changing the database ENUM or adding a database migration.
- Changing scheduler precision or adding one-shot/deduplication behavior.
- Using `activity_trigger.topic` for date triggers.
