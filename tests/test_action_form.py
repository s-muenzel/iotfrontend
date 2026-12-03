import unittest

from action_form import (
    ACTION_TYPES,
    ACTIVITY_ACTION_COMMANDS,
    CONDITION_TYPES,
    build_type_schemas,
    display_date_trigger,
    validate_action_type,
    validate_activity_action_arguments,
    validate_condition_type,
    validate_trigger,
    validate_typed_arguments,
)


class ActionFormTests(unittest.TestCase):
    def test_builds_special_and_default_input_schemas(self):
        schemas = build_type_schemas(["custom"])

        self.assertEqual(schemas["zeit"]["arg1"]["input"], "time")
        self.assertEqual(schemas["zeit"]["arg1"]["step"], 1)
        self.assertEqual(schemas["time"]["arg1"]["input"], "time")
        self.assertEqual(schemas["time"]["arg1"]["step"], 60)
        self.assertEqual(
            schemas["date"]["arg1"],
            {"input": "datetime-local", "step": 60}
        )
        self.assertEqual(schemas["temp"]["arg2"]["step"], 0.1)
        self.assertEqual(schemas["hell"]["arg1"]["max"], 65535)
        self.assertEqual(
            schemas["rollo_last_move"]["arg1"]["input"], "duration"
        )
        self.assertEqual(
            schemas["garage_last_move"]["arg1"]["input"], "duration"
        )
        self.assertEqual(
            schemas["garage_status"],
            {
                "arg1": {
                    "input": "select",
                    "options": {"0": "Offen", "1": "Zu"},
                },
                "arg2": {"input": "none"},
            },
        )
        self.assertEqual(schemas["custom"]["arg1"], {"input": "text"})

    def test_builds_tag_selection_schema_with_one_argument(self):
        schemas = build_type_schemas(["tag"])

        self.assertEqual(
            schemas["tag"]["arg1"]["options"]["Montag"],
            1
        )
        self.assertEqual(schemas["tag"]["arg2"], {"input": "none"})

    def test_builds_activity_action_selectors(self):
        schemas = build_type_schemas(
            ["activity"], activity_options=[(7, "Away"), (12, "Home")]
        )

        self.assertEqual(schemas["activity"]["arg1"], {
            "input": "select",
            "options": {"7": "Away", "12": "Home"},
        })
        self.assertEqual(schemas["activity"]["arg2"], {
            "input": "select",
            "options": {
                command: command for command in ACTIVITY_ACTION_COMMANDS
            },
        })

    def test_accepts_valid_numeric_values(self):
        validate_typed_arguments("temp", ("-10.5", "50"))
        validate_typed_arguments("zeit", ("3601", "86399"))
        validate_typed_arguments("rollo_last_move", ("86400", ""))
        validate_typed_arguments("rollo_last_move", ("86401", ""))
        validate_typed_arguments("rollo_last_move", ("86399000", ""))
        validate_typed_arguments("garage_last_move", ("86399000", ""))
        validate_typed_arguments("garage_status", ("0", ""))
        validate_typed_arguments("garage_status", ("1", ""))

    def test_rejects_values_outside_type_constraints(self):
        with self.assertRaises(ValueError):
            validate_typed_arguments("temp", ("101", ""))
        with self.assertRaises(ValueError):
            validate_typed_arguments("hell", ("1.5", ""))
        with self.assertRaises(ValueError):
            validate_typed_arguments("zeit", ("86400", ""))
        with self.assertRaises(ValueError):
            validate_typed_arguments("heizung_soll", ("4", ""))
        with self.assertRaises(ValueError):
            validate_typed_arguments("rollo_last_move", ("86399001", ""))
        with self.assertRaises(ValueError):
            validate_typed_arguments("garage_last_move", ("86399001", ""))
        with self.assertRaises(ValueError):
            validate_typed_arguments("garage_status", ("2", ""))
        with self.assertRaises(ValueError):
            validate_typed_arguments("garage_status", ("", ""))
        with self.assertRaises(ValueError):
            validate_typed_arguments("garage_status", ("0", "1"))

    def test_validates_tag_values_and_allowed_combinations(self):
        validate_typed_arguments("tag", ("769", ""))

        for values in (("0", ""), ("1024", ""), ("384", ""),
                       ("640", ""), ("64", "1")):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    validate_typed_arguments("tag", values)

    def test_allows_generic_text_arguments(self):
        validate_typed_arguments("custom", ("arbitrary", "text"))

    def test_condition_types_match_controller_registry(self):
        self.assertEqual(
            CONDITION_TYPES,
            (
                "tag", "zeit", "hell", "temp", "heizung_ist",
                "heizung_soll", "rollo_pos", "rollo_mode",
                "rollo_last_move", "garage_status", "garage_last_move"
            )
        )
        validate_condition_type("heizung_ist")
        validate_condition_type("garage_status")
        validate_condition_type("garage_last_move")
        with self.assertRaises(ValueError):
            validate_condition_type("not_a_condition")

    def test_action_types_match_controller_registry(self):
        self.assertEqual(ACTION_TYPES, ("mqtt", "fritz", "http", "activity"))
        validate_action_type("mqtt")
        validate_action_type("fritz")
        validate_action_type("activity")
        with self.assertRaises(ValueError):
            validate_action_type("not_an_action")

    def test_validates_activity_action_target_and_command(self):
        validate_activity_action_arguments(
            ("7", "set-inactive"), [7, 12]
        )
        with self.assertRaisesRegex(ValueError, "existing activity"):
            validate_activity_action_arguments(
                ("99", "set-active"), [7, 12]
            )
        with self.assertRaisesRegex(ValueError, "action command"):
            validate_activity_action_arguments(
                ("7", "activate"), [7, 12]
            )

    def test_validates_and_normalizes_time_triggers(self):
        self.assertEqual(
            validate_trigger("time", "ignored", "82800", "3600"),
            ("time", "", "82800", "3600")
        )
        with self.assertRaises(ValueError):
            validate_trigger("time", "", "82801", "3600")
        with self.assertRaises(ValueError):
            validate_trigger("unknown", "topic", "", "")

    def test_converts_date_triggers_from_berlin_wall_time_to_utc_epoch(self):
        self.assertEqual(
            validate_trigger(
                "date", "ignored", "2000-01-01T01:00", "2000-01-01T02:00"
            ),
            ("date", "", 0, 3600)
        )
        self.assertEqual(
            validate_trigger(
                "date", "", "2000-07-01T02:00", "2000-07-01T03:00"
            ),
            ("date", "", 15724800, 15728400)
        )

    def test_displays_date_trigger_seconds_as_berlin_local_wall_time(self):
        self.assertEqual(display_date_trigger(0), "2000-01-01T01:00")
        self.assertEqual(display_date_trigger(3600), "2000-01-01T02:00")
        self.assertEqual(
            display_date_trigger(0, "%d.%m.%y %H:%M"),
            "01.01.00 01:00"
        )

    def test_resolves_ambiguous_date_trigger_to_earliest_occurrence(self):
        self.assertEqual(
            validate_trigger(
                "date", "", "2024-10-27T02:30", "2024-10-27T02:30"
            ),
            ("date", "", 783304200, 783304200)
        )

    def test_rejects_nonexistent_date_trigger_local_time(self):
        with self.assertRaisesRegex(ValueError, "nonexistent"):
            validate_trigger(
                "date", "", "2024-03-31T02:30", "2024-03-31T03:30"
            )

    def test_date_triggers_require_both_bounds_and_order_them(self):
        for minimum, maximum in (
            ("", "2024-01-01T12:00"),
            ("2024-01-01T12:00", ""),
        ):
            with self.subTest(minimum=minimum, maximum=maximum):
                with self.assertRaisesRegex(ValueError, "both date bounds"):
                    validate_trigger("date", "", minimum, maximum)

        with self.assertRaisesRegex(ValueError, "later than maximum"):
            validate_trigger(
                "date", "", "2024-01-02T12:00", "2024-01-01T12:00"
            )

    def test_preserves_mqtt_and_daily_time_trigger_validation(self):
        self.assertEqual(
            validate_trigger("mqtt", "topic/name", "1", "2"),
            ("mqtt", "topic/name", "1", "2")
        )
        with self.assertRaisesRegex(ValueError, "require a topic"):
            validate_trigger("mqtt", "", "", "")
        self.assertEqual(
            validate_trigger("time", "", "82800", "3600"),
            ("time", "", "82800", "3600")
        )
        with self.assertRaisesRegex(ValueError, "whole-minute"):
            validate_trigger("time", "", "82801", "3600")


if __name__ == "__main__":
    unittest.main()
