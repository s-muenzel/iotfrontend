import unittest

from action_form import (
    ACTION_TYPES,
    CONDITION_TYPES,
    build_type_schemas,
    validate_action_type,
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
        self.assertEqual(schemas["temp"]["arg2"]["step"], 0.1)
        self.assertEqual(schemas["hell"]["arg1"]["max"], 65535)
        self.assertEqual(
            schemas["rollo_last_move"]["arg1"]["input"], "duration"
        )
        self.assertEqual(schemas["custom"]["arg1"], {"input": "text"})

    def test_builds_tag_selection_schema_with_one_argument(self):
        schemas = build_type_schemas(["tag"])

        self.assertEqual(
            schemas["tag"]["arg1"]["options"]["Montag"],
            1
        )
        self.assertEqual(schemas["tag"]["arg2"], {"input": "none"})

    def test_accepts_valid_numeric_values(self):
        validate_typed_arguments("temp", ("-10.5", "50"))
        validate_typed_arguments("zeit", ("3601", "86399"))
        validate_typed_arguments("rollo_last_move", ("86400", ""))
        validate_typed_arguments("rollo_last_move", ("86401", ""))
        validate_typed_arguments("rollo_last_move", ("86399000", ""))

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
                "rollo_last_move"
            )
        )
        validate_condition_type("heizung_ist")
        with self.assertRaises(ValueError):
            validate_condition_type("not_a_condition")

    def test_action_types_match_controller_registry(self):
        self.assertEqual(ACTION_TYPES, ("mqtt", "fritz", "http"))
        validate_action_type("mqtt")
        validate_action_type("fritz")
        with self.assertRaises(ValueError):
            validate_action_type("not_an_action")

    def test_validates_and_normalizes_time_triggers(self):
        self.assertEqual(
            validate_trigger("time", "ignored", "82800", "3600"),
            ("time", "", "82800", "3600")
        )
        with self.assertRaises(ValueError):
            validate_trigger("time", "", "82801", "3600")
        with self.assertRaises(ValueError):
            validate_trigger("unknown", "topic", "", "")


if __name__ == "__main__":
    unittest.main()
