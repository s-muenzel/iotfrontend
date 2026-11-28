# US-002 - Show actions in the activities table

## Feature
[001 - Multiple actions per activity](../001-multiple-activity-actions.md)

## User Story
As a home automation operator, I want an optional **Aktion** column on the activities table, so that I can see the actions attached to each activity without opening its edit page.

## Mermaid diagram

```mermaid
flowchart LR
    Database[(activity_actions)] --> Query[get_activities loads all actions]
    Query --> Summary[Action summaries per activity]
    Summary --> Table[Optional Aktion column]
    Table --> Controls[Sort and filter controls]
```

## Acceptance Criteria

- The activities list includes all actions associated with each activity; activities with no action rows display an empty value safely.
- The **Aktion** column is optional in the same manner as **Bedingungen**, including its matching filter control and valid sort-column index.
- Each displayed summary identifies the action type and its configured arguments; multiple summaries are separated clearly.
- The display does not promise a particular action order.
- Existing columns, filters, sorting, and compact/complete table views continue to work.

## Size Estimate

| Area | Estimated lines |
|---|---:|
| Implementation | 45 |
| Tests | 45 |
| Configuration | 0 |
| **Total** | **90 / 200 maximum** |

## Implementation Notes

- Extend `database.get_activities()` to fetch and group `activity_actions` rows by activity, parallel to its existing condition aggregation.
- Render the grouped summaries in `templates/actions.htm`; update optional-column and filter indexes without changing unrelated table behavior.
- Relevant tests: `tests/test_activity_form_routes.py`.
- This story can be implemented independently of the create/edit form story: existing database rows are sufficient to test list display.

## Verification

- Run `pytest tests/test_activity_form_routes.py`.
- Verify the rendered table for an activity with several actions and one with no actions.
- Verify the optional-column toggle, sorting, filtering, and compact/complete views in a browser.
