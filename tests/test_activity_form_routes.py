import unittest
from unittest.mock import MagicMock, patch

from flask import Flask
import database
import routes_actions


class ActivityFormRouteTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__, template_folder="../templates")
        app.register_blueprint(routes_actions.actions_bp)
        self.client = app.test_client()
        reload_patcher = patch.object(routes_actions.mqtt_handler, "reload_actions")
        self.reload_actions = reload_patcher.start()
        self.addCleanup(reload_patcher.stop)
        activity_options_patcher = patch.object(
            routes_actions.db, "get_activity_options", return_value=[]
        )
        self.get_activity_options = activity_options_patcher.start()
        self.addCleanup(activity_options_patcher.stop)

    def test_actions_table_orders_columns_and_matches_sort_indicators(self):
        with patch.object(
                routes_actions.db, "get_activities",
                return_value=[[
                    "Rule", 7, 1, "Description", "Living room", "Rollo",
                    ["temp (20, 25)"], ["mqtt (topic/one, payload)", "fritz (12345)"],
                    ["mqtt (sensor/temp, 1, 0)"]
                ]]):
            response = self.client.get("/actions")

        self.assertEqual(response.status_code, 200)
        for column, heading in (
                (0, "Status"), (1, "Regel-ID"), (2, "Regel"),
                (3, "Raum"), (4, "Typ"), (5, "Beschreibung"),
                (6, "Bedingungen"), (7, "Aktion")):
            self.assertIn(
                f'data-sort-column="{column}" tabindex="0" aria-sort="none">{heading}'.encode(),
                response.data
            )
            self.assertIn(
                b'class="fa fa-sort sort-indicator"',
                response.data
            )
        headings = [
            response.data.index(b">" + heading.encode() + b"\n")
            for heading in (
                "Status", "Regel-ID", "Regel", "Raum", "Typ",
                "Beschreibung", "Bedingungen", "Aktion"
            )
        ]
        self.assertEqual(headings, sorted(headings))
        self.assertIn(b'data-sort="1"', response.data)
        self.assertIn(b'data-sortable-filterable', response.data)
        self.assertIn(b'data-table-view="compact"', response.data)
        self.assertIn(b'data-table-view="complete"', response.data)
        self.assertIn(b'data-filter-toggle', response.data)
        self.assertNotIn(b"/reloadaktions", response.data)
        trigger_position = response.data.index(
            b'<div class="condition-trigger"><strong>Trigger:</strong> mqtt (sensor/temp, 1, 0)</div>'
        )
        condition_position = response.data.index(b"<div>temp (20, 25)</div>")
        self.assertLess(trigger_position, condition_position)
        self.assertIn(
            b'class="optional-column">mqtt (topic/one, payload); fritz (12345)</td>',
            response.data
        )
        self.assertIn(
            b'data-filter-column="7" aria-label="Aktionen filtern"',
            response.data
        )
        self.assertIn(b'class="action-controls" data-sort="1"', response.data)
        self.assertIn(b'class="optional-column">7</td>', response.data)
        self.assertIn(b"<td>Living room</td>", response.data)
        self.assertIn(b"<td>Rollo</td>", response.data)

    def test_actions_table_renders_activity_id_before_rule_name(self):
        with patch.object(
                routes_actions.db, "get_activities",
                return_value=[[
                    "Rule", 7, 1, "Description", "Living room", "Rollo",
                    [], [], []
                ]]):
            response = self.client.get("/actions")

        self.assertEqual(response.status_code, 200)
        id_heading = response.data.index(b">Regel-ID\n")
        rule_heading = response.data.index(b">Regel\n")
        self.assertLess(id_heading, rule_heading)
        self.assertIn(b'class="optional-column">7</td>', response.data)

    def test_get_activities_includes_conditions_for_matching_activity(self):
        activity_cursor = MagicMock()
        activity_cursor.__iter__.return_value = iter([
            (7, "Rule", "Description", 1, "Living room", "Rollo"),
            (8, "No conditions", None, 0, None, None),
        ])
        condition_cursor = MagicMock()
        condition_cursor.__iter__.return_value = iter([
            (7, "zeit", "3660", "43200"),
            (7, "tag", "885", "0"),
            (7, "rollo_last_move", "86399", ""),
            (7, "garage_status", "0", "0"),
            (7, "garage_last_move", "86400", "172800"),
            (8, "tag", "512", "0"),
            (8, "tag", "128", "0"),
            (8, "rollo_last_move", "86400", ""),
        ])
        trigger_cursor = MagicMock()
        trigger_cursor.__iter__.return_value = iter([
            (7, "mqtt", "sensor/temp", "1", "0"),
            (7, "time", "", "3600", "7200"),
            (8, "date", "", "0", "3600"),
        ])
        action_cursor = MagicMock()
        action_cursor.__iter__.return_value = iter([
            (7, "mqtt", "topic/one", "payload"),
            (7, "fritz", "12345", ""),
            (8, "http", "https://example.test", ""),
        ])
        connection = MagicMock()
        connection.cursor.side_effect = [
            activity_cursor,
            condition_cursor,
            trigger_cursor,
            action_cursor,
        ]

        with patch.object(database, "get_connection", return_value=connection):
            activities = database.get_activities()

        self.assertEqual(activities[0][6], [
            "zeit (01:01, 12:00)",
            "tag (M-M-FSS WE FE)",
            "rollo_last_move (23:59)",
            "garage_status (Offen)",
            "garage_last_move (> 1 Tag, > 2 Tage)",
        ])
        self.assertEqual(activities[1][6], [
            "tag (------- FE)",
            "tag (------- WT)",
            "rollo_last_move (> 1 Tag)",
        ])
        self.assertEqual(activities[0][8], [
            "mqtt (sensor/temp, 1, 0)",
            "time (01:00, 02:00)",
        ])
        self.assertEqual(activities[1][8], ["date (01.01.00 01:00, 01.01.00 02:00)"])
        self.assertEqual(activities[0][7], [
            "mqtt (topic/one, payload)",
            "fritz (12345)",
        ])
        self.assertEqual(activities[1][7], [
            "http (https://example.test)",
        ])
        self.assertIn(
            "FROM activity_conditions",
            condition_cursor.execute.call_args.args[0]
        )
        self.assertIn(
            "FROM activity_trigger",
            trigger_cursor.execute.call_args.args[0]
        )
        self.assertIn(
            "FROM activity_actions",
            action_cursor.execute.call_args.args[0]
        )
        activity_cursor.close.assert_called_once()
        condition_cursor.close.assert_called_once()
        trigger_cursor.close.assert_called_once()
        action_cursor.close.assert_called_once()
        connection.close.assert_called_once()

    def test_database_returns_activity_options_in_name_order(self):
        cursor = MagicMock()
        cursor.__iter__.return_value = iter([
            (12, "Home"),
            (13, "Away"),
        ])
        connection = MagicMock()
        connection.cursor.return_value = cursor

        with patch.object(database, "get_connection", return_value=connection):
            options = database.get_activity_options()

        self.assertEqual(options, [(12, "Home"), (13, "Away")])
        cursor.execute.assert_called_once_with(
            "SELECT id, name FROM activities ORDER BY name, id"
        )
        cursor.close.assert_called_once_with()
        connection.close.assert_called_once_with()

    def test_actions_table_handles_activity_without_action_rows(self):
        with patch.object(
                routes_actions.db, "get_activities",
                return_value=[[
                    "No actions", 8, 0, "", None, "_",
                    [], [], []
                ]]):
            response = self.client.get("/actions")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No actions", response.data)
        self.assertIn(b"<td>_</td>", response.data)
        self.assertIn(
            b'<td class="optional-column"></td>',
            response.data
        )

    def test_create_and_edit_pages_use_one_shared_form(self):
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[["Device", "mqtt/device"]]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=["Tim"]), \
                patch.object(
                    routes_actions.db, "get_triggers",
                    return_value=["sensor/temp"]):
            create_response = self.client.get("/aktion/add")

        details = {
            "actionname": "Rule",
            "description": "Description",
            "raum": "Living room",
            "typ": "Rollo",
            "devicename": "mqtt/device",
            "geraetname": "Device",
            "trigger_liste": ["sensor/temp"],
            "trigger": [["mqtt", "sensor/temp", "", "", 1]],
            "cond_liste": ["temp"],
            "conditions": [["temp", "20", "", 2]],
            "action_liste": [],
            "actions": [["mqtt", "topic", "value", 3]],
        }
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[["Device", "mqtt/device"]]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=["Tim"]), \
                patch.object(
                    routes_actions.db, "get_activity_details",
                    return_value=details):
            edit_response = self.client.get("/action/7")

        for response in (create_response, edit_response):
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data.count(b"<form"), 1)
            self.assertIn(b'class="activity-form-buttons"', response.data)
            self.assertIn(b'href="/actions">Abbruch</a>', response.data)
            self.assertEqual(response.data.count(b'type="submit"'), 1)
            self.assertNotIn(b'data-add-row="trigger"', response.data)
            self.assertEqual(
                response.data.count(
                    b'<fieldset class="w3-card-2 w3-white" data-row="trigger">'
                ),
                1
            )
            self.assertIn(b'data-add-row="action"', response.data)
            self.assertIn(b'data-row-template="action"', response.data)
            self.assertIn(b'Aktion entfernen', response.data)
            self.assertIn(b'data-add-row="condition"', response.data)
            self.assertEqual(
                response.data.count(
                    b'<fieldset class="w3-card-2 w3-white" data-row="action">'
                ),
                2
            )
            self.assertIn(b"<fieldset>\n    <legend>Bedingungen</legend>", response.data)
            self.assertIn(b"<div data-row=\"condition\">", response.data)
            self.assertNotIn(b"<fieldset data-row=\"condition\">", response.data)

        self.assertNotIn(b"data-dirty-save", create_response.data)
        self.assertIn(b"data-dirty-save disabled", edit_response.data)
        self.assertIn(b'value="Rule"', edit_response.data)
        self.assertIn(b'value="sensor/temp"', edit_response.data)
        self.assertIn(b'name="trigger_type"', edit_response.data)
        self.assertIn(b'value="mqtt"', edit_response.data)
        self.assertIn(b'name="raum"', edit_response.data)
        self.assertIn(b'value="Living room"', edit_response.data)
        self.assertIn(b'name="typ"', edit_response.data)
        self.assertIn(
            b'<option value="Rollo"\n            selected>Rollo</option>',
            edit_response.data
        )

    def test_create_page_renders_duration_controls(self):
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=[]), \
                patch.object(
                    routes_actions.db, "get_triggers",
                    return_value=[]):
            response = self.client.get("/aktion/add")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'data-duration-days', response.data)
        self.assertIn(b'data-duration-time', response.data)

    def test_create_page_offers_garage_condition_inputs(self):
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=[]), \
                patch.object(
                    routes_actions.db, "get_triggers",
                    return_value=[]):
            response = self.client.get("/aktion/add")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"garage_status", response.data)
        self.assertIn(b'"0": "Offen"', response.data)
        self.assertIn(b'"1": "Zu"', response.data)
        self.assertIn(b"garage_last_move", response.data)

    def test_create_and_edit_forms_offer_named_activity_action_choices(self):
        activity_options = [(12, "Home"), (13, "Away")]
        self.get_activity_options.return_value = activity_options
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=[]), \
                patch.object(
                    routes_actions.db, "get_triggers",
                    return_value=[]):
            create_response = self.client.get("/aktion/add")

        details = {
            "actionname": "Rule",
            "description": "",
            "raum": "",
            "typ": "_",
            "devicename": "",
            "geraetname": "unbekannt",
            "trigger_liste": [],
            "trigger": [["mqtt", "topic", "", "", 1]],
            "cond_liste": [],
            "conditions": [["temp", "20", "", 2]],
            "action_liste": [],
            "actions": [["activity", "12", "set-inactive", 3]],
        }
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=[]), \
                patch.object(
                    routes_actions.db, "get_activity_details",
                    return_value=details):
            edit_response = self.client.get("/action/7")

        for response in (create_response, edit_response):
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'"12": "Home"', response.data)
            self.assertIn(b'"13": "Away"', response.data)
            self.assertIn(b'"set-active": "set-active"', response.data)
            self.assertIn(b'"set-inactive": "set-inactive"', response.data)
            self.assertIn(b'"delete": "delete"', response.data)
            self.assertIn(b'<option value="activity"', response.data)

        self.assertIn(b'value="12"', edit_response.data)
        self.assertIn(b'value="set-inactive"', edit_response.data)

    def test_create_and_edit_pages_render_date_trigger_controls(self):
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=[]), \
                patch.object(
                    routes_actions.db, "get_triggers",
                    return_value=[]):
            create_response = self.client.get("/aktion/add")

        details = {
            "actionname": "Date rule",
            "description": "",
            "raum": "",
            "typ": "_",
            "devicename": "",
            "geraetname": "unbekannt",
            "trigger_liste": [],
            "trigger": [["date", "", 0, 3600, 1]],
            "cond_liste": [],
            "conditions": [["temp", "20", "", 2]],
            "action_liste": [],
            "actions": [["mqtt", "topic", "value", 3]],
        }
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=[]), \
                patch.object(
                    routes_actions.db, "get_activity_details",
                    return_value=details):
            edit_response = self.client.get("/action/7")

        for response in (create_response, edit_response):
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'<option value="date"', response.data)
            self.assertIn(b'data-typed-control="datetime-local"', response.data)
            self.assertIn(b'data-trigger-topic-fallback', response.data)
            self.assertIn(b'"input": "datetime-local"', response.data)

        self.assertIn(
            b'<option value="date" selected>Datum</option>',
            edit_response.data
        )
        self.assertIn(b'value="2000-01-01T01:00"', edit_response.data)
        self.assertIn(b'value="2000-01-01T02:00"', edit_response.data)

    def test_edit_page_renders_every_saved_action(self):
        details = {
            "actionname": "Rule",
            "description": "Description",
            "raum": "Living room",
            "typ": "Rollo",
            "devicename": "mqtt/device",
            "geraetname": "Device",
            "trigger_liste": ["sensor/temp"],
            "trigger": [["mqtt", "sensor/temp", "", "", 1]],
            "cond_liste": ["temp"],
            "conditions": [["temp", "20", "", 2]],
            "action_liste": ["mqtt", "fritz"],
            "actions": [
                ["mqtt", "topic/one", "payload", 3],
                ["fritz", "12345", "", 4],
            ],
        }
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[["Device", "mqtt/device"]]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=[]), \
                patch.object(
                    routes_actions.db, "get_activity_details",
                    return_value=details):
            response = self.client.get("/action/7")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data.count(
                b'<fieldset class="w3-card-2 w3-white" data-row="action">'
            ),
            3,
        )
        self.assertIn(b'value="topic/one"', response.data)
        self.assertIn(b'value="12345"', response.data)

    def test_activity_devices_include_database_heating_rooms(self):
        with patch.object(
                routes_actions.db, "get_activity_devices",
                return_value=[["Device", "mqtt/device"]]), \
                patch.object(
                    routes_actions.db, "get_heating_rooms",
                    return_value=["Tim", "Eva"]) as get_rooms:
            devices = routes_actions._get_activity_devices()

        self.assertEqual(devices, [
            ["Device", "mqtt/device"],
            ["Tim", "Tim"],
            ["Eva", "Eva"],
        ])
        get_rooms.assert_called_once_with()

    def test_save_activity_persists_one_trigger_and_action(self):
        submitted = []
        with patch.object(
                routes_actions.db, "get_next_activity_id",
                return_value=23), \
                patch.object(
                    routes_actions.db, "save_activity",
                    side_effect=lambda *args, **kwargs:
                    submitted.append((args, kwargs)) or True):
            response = self.client.post("/save_activity", data={
                "a_name": "New rule",
                "a_desc": "Description",
                "raum": "Kitchen",
                "typ": "Leuchte",
                "a_dev": "mqtt/device",
                "trigger_topic": ["topic/one"],
                "trigger_min": [""],
                "trigger_max": [""],
                "action_type": ["mqtt"],
                "action_arg1": ["first"],
                "action_arg2": [""],
                "condition_type": ["tag", "temp"],
                "condition_min": ["1", "20"],
                "condition_max": ["", ""],
            })

        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.location.endswith("/actions"))
        self.reload_actions.assert_called_once_with()
        args, kwargs = submitted[0]
        self.assertEqual(args[0], 23)
        self.assertEqual(args[4], [("mqtt", "topic/one", "", "")])
        self.assertEqual(args[5], [("mqtt", "first", "")])
        self.assertEqual(args[6][0], ("tag", "1", "0"))
        self.assertTrue(kwargs["create"])
        self.assertEqual(kwargs["raum"], "Kitchen")
        self.assertEqual(kwargs["typ"], "Leuchte")

    def test_save_activity_updates_existing_rule(self):
        submitted = []
        with patch.object(
                routes_actions.db, "save_activity",
                side_effect=lambda *args, **kwargs:
                submitted.append((args, kwargs)) or True):
            response = self.client.post("/save_activity", data={
                "actionid": "7",
                "a_name": "Updated rule",
                "a_desc": "",
                "raum": "Office",
                "typ": "Heizung",
                "a_dev": "mqtt/device",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.location.endswith("/action/7"))
        self.reload_actions.assert_called_once_with()
        args, kwargs = submitted[0]
        self.assertEqual(args[0], 7)
        self.assertEqual(args[5], [("mqtt", "topic", "value")])
        self.assertFalse(kwargs["create"])
        self.assertEqual(kwargs["raum"], "Office")
        self.assertEqual(kwargs["typ"], "Heizung")

    def test_activity_status_toggle_reloads_actions(self):
        with patch.object(
                routes_actions.db, "update_activity_status",
                return_value=True):
            response = self.client.get("/aktion/SchalteUm/7")

        self.assertEqual(response.status_code, 307)
        self.assertTrue(response.location.endswith("/actions"))
        self.reload_actions.assert_called_once_with()

    def test_activity_delete_reloads_actions(self):
        with patch.object(
                routes_actions.db, "delete_activity",
                return_value=True):
            response = self.client.get("/aktiondelete?actionid=7")

        self.assertEqual(response.status_code, 307)
        self.assertTrue(response.location.endswith("/actions"))
        self.reload_actions.assert_called_once_with()

    def test_save_activity_rejects_unknown_activity_type(self):
        with patch.object(routes_actions.db, "save_activity") as save:
            response = self.client.post("/save_activity", data={
                "a_name": "Rule",
                "raum": "Office",
                "typ": "Unknown",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 400)
        save.assert_not_called()

    def test_save_activity_stores_time_trigger_without_topic(self):
        submitted = []
        with patch.object(
                routes_actions.db, "save_activity",
                side_effect=lambda *args, **kwargs:
                submitted.append((args, kwargs)) or True):
            response = self.client.post("/save_activity", data={
                "a_name": "Time rule",
                "trigger_type": "time",
                "trigger_topic": "must be ignored",
                "trigger_min": "82800",
                "trigger_max": "3600",
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 303)
        self.assertEqual(submitted[0][0][4], [("time", "", "82800", "3600")])

    def test_save_activity_converts_date_trigger_bounds_for_create_and_edit(self):
        submitted = []
        with patch.object(
                routes_actions.db, "get_next_activity_id",
                return_value=23), \
                patch.object(
                    routes_actions.db, "save_activity",
                    side_effect=lambda *args, **kwargs:
                    submitted.append((args, kwargs)) or True):
            for action_id in ("", "7"):
                with self.subTest(action_id=action_id):
                    data = {
                        "actionid": action_id,
                        "a_name": "Date rule",
                        "trigger_type": "date",
                        "trigger_topic": "",
                        "trigger_min": "2000-01-01T01:00",
                        "trigger_max": "2000-01-01T02:00",
                        "action_type": "mqtt",
                        "action_arg1": "topic",
                        "action_arg2": "value",
                        "condition_type": "temp",
                        "condition_min": "20",
                        "condition_max": "",
                    }
                    response = self.client.post("/save_activity", data=data)
                    self.assertEqual(response.status_code, 303)

        self.assertEqual(len(submitted), 2)
        self.assertEqual(
            submitted[0][0][4],
            [("date", "", 0, 3600)]
        )
        self.assertEqual(
            submitted[1][0][4],
            [("date", "", 0, 3600)]
        )
        self.assertTrue(submitted[0][1]["create"])
        self.assertFalse(submitted[1][1]["create"])

    def test_save_activity_rejects_time_trigger_seconds(self):
        with patch.object(routes_actions.db, "save_activity") as save:
            response = self.client.post("/save_activity", data={
                "a_name": "Time rule",
                "trigger_type": "time",
                "trigger_topic": "",
                "trigger_min": "82801",
                "trigger_max": "3600",
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 400)
        save.assert_not_called()

    def test_save_activity_accepts_rollo_last_move_over_one_day(self):
        submitted = []
        with patch.object(
                routes_actions.db, "save_activity",
                side_effect=lambda *args, **kwargs:
                submitted.append((args, kwargs)) or True):
            response = self.client.post("/save_activity", data={
                "a_name": "Updated rule",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "rollo_last_move",
                "condition_min": "86400",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 303)
        self.assertEqual(submitted[0][0][6], [
            ("rollo_last_move", "86400", "")
        ])

    def test_save_activity_persists_garage_status_with_zero_maximum(self):
        submitted = []
        with patch.object(
                routes_actions.db, "save_activity",
                side_effect=lambda *args, **kwargs:
                submitted.append((args, kwargs)) or True):
            response = self.client.post("/save_activity", data={
                "a_name": "Garage rule",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "garage_status",
                "condition_min": "0",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 303)
        self.assertEqual(submitted[0][0][6], [
            ("garage_status", "0", "0")
        ])

    def test_save_activity_rejects_invalid_garage_status(self):
        with patch.object(
                routes_actions.db, "save_activity", return_value=True) as save:
            response = self.client.post("/save_activity", data={
                "a_name": "Garage rule",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "garage_status",
                "condition_min": "2",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 400)
        save.assert_not_called()

    def test_save_activity_accepts_garage_last_move_duration(self):
        submitted = []
        with patch.object(
                routes_actions.db, "save_activity",
                side_effect=lambda *args, **kwargs:
                submitted.append((args, kwargs)) or True):
            response = self.client.post("/save_activity", data={
                "a_name": "Garage movement rule",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "garage_last_move",
                "condition_min": "86400",
                "condition_max": "172800",
            })

        self.assertEqual(response.status_code, 303)
        self.assertEqual(submitted[0][0][6], [
            ("garage_last_move", "86400", "172800")
        ])

    def test_save_activity_persists_multiple_actions(self):
        submitted = []
        with patch.object(
                routes_actions.db, "save_activity",
                side_effect=lambda *args, **kwargs:
                submitted.append((args, kwargs)) or True):
            response = self.client.post("/save_activity", data={
                "a_name": "Rule",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": ["mqtt", "fritz"],
                "action_arg1": ["first/topic", "12345"],
                "action_arg2": ["payload", ""],
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 303)
        args, kwargs = submitted[0]
        self.assertEqual(args[5], [
            ("mqtt", "first/topic", "payload"),
            ("fritz", "12345", ""),
        ])
        self.assertTrue(kwargs["create"])

    def test_save_activity_persists_activity_action(self):
        self.get_activity_options.return_value = [(12, "Home")]
        with patch.object(
                routes_actions.db, "save_activity", return_value=True) as save:
            response = self.client.post("/save_activity", data={
                "a_name": "Rule",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": "activity",
                "action_arg1": "12",
                "action_arg2": "set-active",
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 303)
        save.assert_called_once()
        self.assertEqual(save.call_args.args[5], [
            ("activity", "12", "set-active"),
        ])

    def test_save_activity_rejects_unknown_activity_action_arguments(self):
        self.get_activity_options.return_value = [(12, "Home")]
        for target, command in (("99", "set-active"), ("12", "activate")):
            with self.subTest(target=target, command=command), \
                    patch.object(
                        routes_actions.db, "save_activity") as save:
                response = self.client.post("/save_activity", data={
                    "a_name": "Rule",
                    "trigger_topic": "topic",
                    "trigger_min": "",
                    "trigger_max": "",
                    "action_type": "activity",
                    "action_arg1": target,
                    "action_arg2": command,
                    "condition_type": "temp",
                    "condition_min": "20",
                    "condition_max": "",
                })

            self.assertEqual(response.status_code, 400)
            save.assert_not_called()

    def test_save_activity_rejects_no_actions(self):
        with patch.object(routes_actions.db, "save_activity") as save:
            response = self.client.post("/save_activity", data={
                "a_name": "Rule",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 400)
        save.assert_not_called()

    def test_save_activity_rejects_incomplete_action_fields(self):
        with patch.object(routes_actions.db, "save_activity") as save:
            response = self.client.post("/save_activity", data={
                "a_name": "Rule",
                "trigger_topic": "topic",
                "trigger_min": "",
                "trigger_max": "",
                "action_type": ["mqtt", "fritz"],
                "action_arg1": ["only-one-value"],
                "action_arg2": ["", ""],
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 400)
        save.assert_not_called()

    def test_save_activity_rejects_multiple_triggers(self):
        with patch.object(routes_actions.db, "save_activity") as save:
            response = self.client.post("/save_activity", data={
                "a_name": "Rule",
                "trigger_topic": ["topic/one", "topic/two"],
                "trigger_min": ["", ""],
                "trigger_max": ["", ""],
                "action_type": "mqtt",
                "action_arg1": "topic",
                "action_arg2": "value",
                "condition_type": "temp",
                "condition_min": "20",
                "condition_max": "",
            })

        self.assertEqual(response.status_code, 400)
        save.assert_not_called()

    def test_database_save_activity_persists_all_action_rows_in_transaction(self):
        connection = MagicMock()
        cursor = MagicMock()
        connection.cursor.return_value = cursor

        with patch.object(database, "get_connection", return_value=connection):
            saved = database.save_activity(
                7,
                "Rule",
                "mqtt/device",
                "Description",
                [("mqtt", "topic", "", "")],
                [
                    ("mqtt", "first/topic", "payload"),
                    ("fritz", "12345", ""),
                ],
                [("temp", "20", "")],
                create=True,
                raum="Living room",
                typ="Rollo",
            )

        self.assertTrue(saved)
        action_inserts = [
            call for call in cursor.execute.call_args_list
            if "INSERT INTO activity_actions" in call.args[0]
        ]
        self.assertEqual(len(action_inserts), 2)
        self.assertEqual(
            [call.args[1] for call in action_inserts],
            [
                (7, "mqtt", "first/topic", "payload"),
                (7, "fritz", "12345", ""),
            ],
        )
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        cursor.close.assert_called_once()
        connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
