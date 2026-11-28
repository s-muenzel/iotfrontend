# US-006 - Reuse the shared error UI across the frontend

## Feature
[001 - Multiple actions per activity](../001-multiple-activity-actions.md)

## User Story
As a home automation operator, I want existing frontend errors and controller errors to use the same banner and history dialog, so that errors are displayed consistently across pages.

## Mermaid diagram

```mermaid
flowchart TD
    Sources[Existing and FEHLER error sources] --> History[Shared history from US-005]
    History --> SharedUI[Existing banner and history dialog]
    SharedUI -->|Unacknowledged| Visible[Keep alert visible]
    Visible -->|Acknowledge| Acknowledged[Retain entry as acknowledged]
    Acknowledged --> Indicator[Show small reopen indicator]
    Indicator -->|Open| Reopened[Display acknowledged entry]
    Visible -->|Clear| Removed[Remove entry]
    Reopened -->|Clear| Removed
    Removed --> Empty{History empty?}
    Empty -->|Yes| Hidden[Hide indicator]
```

## Acceptance Criteria

- Depends on [US-005](US-005-retain-error-history.md).
- One shared error banner and history dialog are available across `iotfrontend` pages; do not add a separate activity-page error widget or parallel local history.
- The existing `Fehlermeldung()` entry point continues to display and record current frontend notifications, while polling/refresh also receives backend history and `FEHLER` messages.
- Unacknowledged errors stay visible until acknowledged or cleared; remove the existing automatic timeout for errors that must remain visible.
- Acknowledging an error retains it in history and replaces its full notification with the existing small history indicator, which reopens/displays the entry.
- An operator can individually clear an entry; clearing removes it from history.
- The reopen indicator is hidden when history is empty.
- Existing route error response/status behavior and activity list behavior, including optional columns, remain functional.

## Size Estimate

| Area | Estimated lines |
|---|---:|
| Implementation | 105 |
| Tests | 75 |
| Configuration | 0 |
| **Total** | **180 / 200 maximum** |

## Implementation Notes

- Reuse the current banner `#fehler_meldung`, history button `#fehler_verlauf_button`, and dialog `#fehler_verlauf_dialog` from `templates/top.htm`; factor them into a shared partial/component included by `templates/site_page.htm`.
- Replace the dashboard-only 20-entry browser array and 10-second dismissal behavior with the canonical 10-entry store from US-005. Keep `Fehlermeldung()` as a compatibility adapter to the shared flow, not a second store.
- Ensure `static/heizung.js` notifications, initial server-provided heating errors, server `_error_response()` paths, and MQTT `FEHLER` entries use the shared presentation.
- Add template/route tests covering the shared component across pages and existing error response behavior in `tests/test_heating_status.py`, `tests/test_activity_form_routes.py`, and focused tests as needed.
- No frontend build configuration currently needs to change.

## Verification

- Run focused tests for the shared error component, heating feedback, and route errors, then the frontend's full test suite.
- In a browser, confirm the dashboard's existing heating error and an MQTT `FEHLER` message appear in the same banner/history dialog; confirm other pages use the same presentation.
- Acknowledge, reopen, and clear entries; confirm the 10-entry cap, no timeout before acknowledgement/clear, and hidden indicator when history is empty.
- Leave a page open while a new `FEHLER` message arrives and confirm the shared history updates without a full page reload.
