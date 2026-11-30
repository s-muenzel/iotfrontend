# US-002 - Date trigger form controls

## Feature
[001 - Add date triggers](../001-add-date-trigger.md)

## User Story
As a home user, I want to select a date trigger and enter its minimum and maximum date/time, so that I can configure an activity for a bounded calendar period.

## Mermaid diagram
```mermaid
flowchart LR
  User[Home user] --> Select[Select date trigger]
  Select --> Controls[Enter min/max date and time]
  Controls --> Canonical[US-001 validates and converts values]
  Canonical --> Save[Save activity with empty topic]
  Save --> Edit[Edit form displays saved date/time values]
```

## Acceptance Criteria
- The trigger selector offers `date` for new and existing activity forms.
- Selecting `date` shows minute-precision date/time controls for both `min` and `max`; the MQTT topic control is not required or used.
- Submitting the form sends date/time values to the US-001 validation/conversion path and persists the trigger with `typ=date`, an empty topic, and canonical bounds.
- Editing a saved date trigger displays the same `Europe/Berlin` local date/time values that were saved.
- Invalid values are shown as form validation errors; existing MQTT and `time` forms retain their behavior.

## Size Estimate
| Area | Estimated lines |
|---|---:|
| Implementation | 70 |
| Tests | 45 |
| Configuration | 0 |
| **Total** | **115 / 200 maximum** |

## Implementation Notes
- Depends on US-001 for canonical conversion and validation.
- Update [action.htm](../../templates/action.htm), [typed_value.htm](../../templates/partials/typed_value.htm), and [action-form.js](../../static/action-form.js) using the existing type-dependent control pattern.
- Keep frontend database writes on the existing generic trigger persistence path in [database.py](../../database.py); do not add a schema migration.
- Add rendering and submission coverage in [test_activity_form_routes.py](../../tests/test_activity_form_routes.py), plus any focused form validation coverage in [test_action_form.py](../../tests/test_action_form.py).
- Document date trigger selection and storage semantics in [README.md](../../README.md).

## Verification
- Run the focused action form and activity route tests.
- Manually verify create and edit views in a browser, including changing between trigger types and confirming saved values round-trip.
- Confirm saved date rows use an empty topic and preserve MQTT/time trigger behavior.
