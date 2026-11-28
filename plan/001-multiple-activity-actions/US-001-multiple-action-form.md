# US-001 - Create and edit multiple activity actions

## Feature
[001 - Multiple actions per activity](../001-multiple-activity-actions.md)

## User Story
As a home automation operator, I want to add, edit, and remove multiple actions on an activity, so that one activity can perform several configured operations.

## Mermaid diagram

```mermaid
flowchart LR
    Operator --> Form[Shared create/edit form]
    Form --> Rows[One or more action rows]
    Rows --> Validate[Validate each row and require at least one]
    Validate --> Save[Save complete action list]
    Save --> Database[(activity_actions)]
```

## Acceptance Criteria

- Creating and editing an activity supports one or more action rows.
- Existing actions all appear when editing; adding, changing, or removing an action is reflected after save and reload.
- The form prevents removing the final action, and the server rejects submissions with no actions or incomplete parallel fields.
- A single-action activity continues to save and edit as before.
- Related action rows are saved using the existing activity persistence transaction; no action is silently dropped.

## Size Estimate

| Area | Estimated lines |
|---|---:|
| Implementation | 70 |
| Tests | 75 |
| Configuration | 0 |
| **Total** | **145 / 200 maximum** |

## Implementation Notes

- Extend the shared action form in `templates/action.htm` and action-row behavior in `static/action-form.js`; preserve typed argument validation.
- Update `routes_actions.save_activity()` and `_form_rows()` handling to accept repeated action fields while enforcing at least one valid action.
- Reuse `database.get_activity_details()` and `database.save_activity()` behavior for reading and replacing related rows; add database-layer coverage to ensure all submitted rows persist.
- Update `README.md` if needed to describe activities with multiple actions and the retained one-or-more constraint.
- Relevant tests: `tests/test_activity_form_routes.py` and
  `tests/test_action_form.py`; add focused database persistence coverage (in
  that file or a new `tests/test_activity_persistence.py`).
- No configuration or schema change is planned. Confirm existing database constraints permit multiple rows per activity before implementation.

## Verification

- Run `pytest tests/test_activity_form_routes.py tests/test_action_form.py`.
- Verify create and edit requests with one and multiple actions; confirm a zero-action submission is rejected without saving.
- In a browser, add and remove rows, verify the final row cannot be removed, save, reload, and confirm all configured actions remain.
