# US-004 - Publish action failures to MQTT

## Feature
[001 - Multiple actions per activity](../001-multiple-activity-actions.md)

## User Story
As a home automation operator, I want the controller to publish a concise error when an action fails, so that the frontend can surface the failure.

## Mermaid diagram

```mermaid
flowchart TD
    Execute[Attempt attached action] --> Result{Action succeeds?}
    Result -->|Yes| Continue[Continue normal execution]
    Result -->|No| Stop[Stop remaining actions]
    Stop --> Log[Log activity/action and failure details]
    Log --> Publish[Publish short description to MQTT FEHLER]
    Publish -->|Publish fails| PublishLog[Log notification failure]
```

## Acceptance Criteria

- Depends on [US-003](US-003-execute-multiple-actions.md).
- On the first action failure, execution stops and the controller publishes a short error description on exactly the MQTT topic `FEHLER`.
- Controller logs contain sufficient activity/action context and failure details; the MQTT payload remains concise and suitable for display.
- If publishing the error notification fails, that failure is logged; the
  activity remains failed and is not recorded as successful.
- A successful action does not publish an error, and activity history/counter behavior remains as defined in US-003.

## Size Estimate

| Area | Estimated lines |
|---|---:|
| Implementation | 50 |
| Tests | 50 |
| Configuration | 0 |
| **Total** | **100 / 200 maximum** |

## Implementation Notes

- Implement the failure notification in `iotcontroler/controler.py` using the controller's existing MQTT client and publish conventions.
- Keep error publication separate from normal configured action dispatch to avoid treating notification as an activity action.
- Extend `iotcontroler/tests/test_controller_actions.py` with success, action-failure, and MQTT-publish-failure cases.
- Update `iotcontroler/README.md` to document the `FEHLER` failure notification.
- No configuration change is planned; confirm the controller can publish using its existing broker connection.

## Verification

- From `iotcontroler`, run `pytest tests/test_controller_actions.py`.
- Verify the exact topic and concise payload using a mocked MQTT client.
- Verify a failed notification is logged and that no remaining configured action is attempted after the original action failure.
