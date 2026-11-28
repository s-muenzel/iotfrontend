# US-005 - Unify frontend error sources in shared history

## Feature
[001 - Multiple actions per activity](../001-multiple-activity-actions.md)

## User Story
As a home automation operator, I want controller and existing frontend errors to enter one bounded shared history, so that I can acknowledge, reopen, or clear them consistently.

## Mermaid diagram

```mermaid
flowchart LR
    MQTT[MQTT FEHLER] --> Handler[Frontend MQTT handler]
    Legacy[Existing Fehlermeldung and route errors] --> Handler
    Handler --> History[One shared process-memory history]
    History --> Limit[Keep newest 10 entries]
    Routes[Read, acknowledge, clear routes] <--> History
    Restart[Frontend restart] --> Empty[History resets]
```

## Acceptance Criteria

- The frontend subscribes to MQTT topic `FEHLER` and adds each received message to the canonical shared process-memory error history.
- Existing `Fehlermeldung()` notifications and server-rendered error messages use the same history and message contract; no second browser-only error list is maintained.
- The history never contains more than 10 entries; when a new message exceeds the limit, the oldest entry is removed.
- Each entry can be acknowledged without removing it, and can be individually cleared from history.
- Each entry retains its message and timestamp, preserving the existing error dialog's timestamped history behavior.
- Read/acknowledge/clear routes expose the state and mutations needed by the UI; clearing the final entry yields an empty history.
- The history is shared by frontend users and resets when the frontend process restarts; it is not written to the database.
- Existing HTTP status codes and machine-readable response contracts remain unchanged when server errors are consolidated.
- MQTT payloads and existing messages are handled as text and remain escaped when rendered by the UI.

## Size Estimate

| Area | Estimated lines |
|---|---:|
| Implementation | 95 |
| Tests | 75 |
| Configuration | 0 |
| **Total** | **170 / 200 maximum** |

## Implementation Notes

- Extend `mqtt_handler.py` subscription and `on_message()` handling; use a bounded, concurrency-safe in-process store for message and acknowledgement state.
- Adapt the existing `Fehlermeldung()` producer path and server-side error handling in `routes_web.py`, `routes_actions.py`, and `routes_status.py` to submit to the same history without changing response status/format contracts.
- Expose history, acknowledge, and per-entry clear operations through Flask routes, following existing patterns in `routes_status.py`.
- Test existing heating feedback and route error compatibility alongside history state and routes in `tests/test_heating_status.py`, `tests/test_activity_form_routes.py`, and `tests/test_mqtt_handler.py` or a focused new test module.
- [US-006](US-006-display-and-acknowledge-errors.md) reuses the existing UI for the unified history.

## Verification

- Run `pytest tests/test_mqtt_handler.py tests/test_heating_status.py tests/test_activity_form_routes.py` and any focused new route tests.
- Test new message ingestion, 10-entry cap and oldest-entry eviction, acknowledgement retention, per-entry clear, and empty history.
- Confirm existing `Fehlermeldung()` and server error paths feed the same canonical history without altering their response contracts.
- Verify the in-memory history is reset by initializing a fresh process/store instance.
