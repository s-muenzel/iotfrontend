"""Shared input metadata and validation for action and condition forms."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from check_types import CHECK_TYPE_RANGES, TAG_BITS, TAG_MASK


# Keep in sync with the keys in iotcontroler/controller/conditions.
CONDITION_TYPES = (
    "tag",
    "zeit",
    "hell",
    "temp",
    "heizung_ist",
    "heizung_soll",
    "rollo_pos",
    "rollo_mode",
    "rollo_last_move",
    "garage_status",
    "garage_last_move",
)

# Keep in sync with the keys in iotcontroler/controler.py:ACTION_FUNCTIONS.
ACTION_TYPES = ("mqtt", "fritz", "http", "activity")
ACTIVITY_ACTION_COMMANDS = ("set-active", "set-inactive", "delete")
TRIGGER_TYPES = ("mqtt", "time", "date")
ACTIVITY_CATEGORIES = ("_", "Rollo", "Heizung", "Leuchte")

_BERLIN_TIMEZONE = ZoneInfo("Europe/Berlin")
_TRIGGER_EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)


_ARGUMENT_INPUTS = {
    "zeit": {"input": "time", "step": 1},
    "time": {"input": "time", "step": 60},
    "date": {"input": "datetime-local", "step": 60},
    "hell": {"input": "number", "step": 1},
    "temp": {"input": "number", "step": 0.1},
    "heizung_ist": {"input": "number", "step": 0.5},
    "heizung_soll": {"input": "number", "step": 0.5},
    "rollo_pos": {"input": "number", "step": 1},
    "rollo_mode": {"input": "number", "step": 1},
    "rollo_last_move": {"input": "duration", "step": 1},
    "garage_status": {"input": "select", "step": 1},
    "garage_last_move": {"input": "duration", "step": 1},
}

_TAG_INCOMPATIBLE_COMBINATIONS = (
    ("Werktag", "Wochenende"),
    ("Werktag", "Feiertag"),
)


def build_type_schemas(types, activity_options=()):
    """Build the form schema for known types, including special input types."""
    type_names = set(types) | set(CHECK_TYPE_RANGES) | set(TRIGGER_TYPES)
    schemas = {}

    for type_name in type_names:
        if type_name == "tag":
            schemas[type_name] = {
                "arg1": {
                    "input": "tag",
                    "options": dict(TAG_BITS),
                    "incompatible": _TAG_INCOMPATIBLE_COMBINATIONS,
                },
                "arg2": {"input": "none"},
            }
            continue

        if type_name == "garage_status":
            schemas[type_name] = {
                "arg1": {
                    "input": "select",
                    "options": {"0": "Offen", "1": "Zu"},
                },
                "arg2": {"input": "none"},
            }
            continue

        if type_name == "activity":
            schemas[type_name] = {
                "arg1": {
                    "input": "select",
                    "options": {
                        str(activity_id): name
                        for activity_id, name in activity_options
                    },
                },
                "arg2": {
                    "input": "select",
                    "options": {
                        command: command
                        for command in ACTIVITY_ACTION_COMMANDS
                    },
                },
            }
            continue

        argument_schema = _ARGUMENT_INPUTS.get(
            type_name, {"input": "text"}
        )
        ranges = CHECK_TYPE_RANGES.get(type_name)
        if ranges:
            argument_schema = dict(argument_schema)
            argument_schema["min"] = min(bounds[0] for bounds in ranges)
            argument_schema["max"] = max(bounds[1] for bounds in ranges)
            argument_schema["ranges"] = ranges
        schemas[type_name] = {
            "arg1": dict(argument_schema),
            "arg2": dict(argument_schema),
        }

    return schemas


def validate_typed_arguments(type_name, values):
    """Reject values that do not satisfy a type's numeric input constraints."""
    if type_name == "tag":
        _validate_tag_arguments(values)
        return

    if type_name == "garage_status":
        status, unused_maximum = values
        if status not in ("0", 0, "1", 1):
            raise ValueError("Select Offen (0) or Zu (1) for garage status")
        if unused_maximum not in ("", None, 0, "0"):
            raise ValueError("Garage status uses one value; Max must be 0")
        return

    schema = _ARGUMENT_INPUTS.get(type_name, {"input": "text"})
    ranges = CHECK_TYPE_RANGES.get(type_name)

    for index, value in enumerate(values, start=1):
        if schema["input"] == "text" or value == "":
            continue

        try:
            number = Decimal(value)
        except (InvalidOperation, TypeError):
            raise ValueError(
                "Argument {} must be a valid number".format(index)
            ) from None

        if not number.is_finite():
            raise ValueError(
                "Argument {} must be a finite number".format(index)
            )

        if not ranges:
            continue

        allowed_ranges = tuple(
            (Decimal(str(minimum)), Decimal(str(maximum)))
            for minimum, maximum in ranges
        )
        if not any(minimum <= number <= maximum
                   for minimum, maximum in allowed_ranges):
            range_description = " or ".join(
                "{} to {}".format(minimum, maximum)
                for minimum, maximum in allowed_ranges
            )
            raise ValueError(
                "Argument {} must be in range {}".format(
                    index, range_description
                )
            )

        step = Decimal(str(schema["step"]))
        if (number - allowed_ranges[0][0]) % step:
            raise ValueError(
                "Argument {} must use increments of {}".format(index, step)
            )


def _validate_tag_arguments(values):
    """Validate a tag bitfield supplied in Min, with Max left empty."""
    minimum, maximum = values
    if maximum not in ("", 0, "0"):
        raise ValueError("Tag conditions use Min only; Max must be 0")
    try:
        number = Decimal(minimum)
    except (InvalidOperation, TypeError):
        raise ValueError("Min must contain at least one tag value") from None

    if not number.is_finite() or number != number.to_integral_value():
        raise ValueError("Min must contain a valid tag selection")

    mask = int(number)
    if mask <= 0 or mask & ~TAG_MASK:
        raise ValueError("Min must contain a valid tag selection")

    selected = {
        name for name, bit in TAG_BITS.items()
        if mask & bit
    }
    if any(set(combination).issubset(selected)
           for combination in _TAG_INCOMPATIBLE_COMBINATIONS):
        raise ValueError(
            "Werktag cannot be combined with Wochenende or Feiertag"
        )


def validate_condition_type(type_name):
    """Reject condition types that are not supported by the controller."""
    if type_name not in CONDITION_TYPES:
        raise ValueError("Select a valid condition type")


def validate_action_type(type_name):
    """Reject action types that are not supported by the controller."""
    if type_name not in ACTION_TYPES:
        raise ValueError("Select a valid action type")


def validate_activity_action_arguments(values, activity_ids):
    """Validate an activity target and one of its supported commands."""
    activity_id, command = values
    try:
        target_id = int(activity_id)
    except (TypeError, ValueError):
        raise ValueError("Select an existing activity") from None

    if target_id <= 0 or str(target_id) not in {
            str(candidate_id) for candidate_id in activity_ids}:
        raise ValueError("Select an existing activity")
    if command not in ACTIVITY_ACTION_COMMANDS:
        raise ValueError("Select a valid activity action command")


def validate_activity_category(category):
    """Reject activity categories that are not supported by the database."""
    if category not in ACTIVITY_CATEGORIES:
        raise ValueError("Select a valid activity type")


def validate_trigger(type_name, topic, minimum, maximum):
    """Validate a trigger and return its normalized database values."""
    if type_name not in TRIGGER_TYPES:
        raise ValueError("Select a valid trigger type")

    if type_name == "mqtt":
        if not topic:
            raise ValueError("MQTT triggers require a topic")
        return type_name, topic, minimum, maximum

    if type_name == "date":
        if not minimum or not maximum:
            raise ValueError("Date triggers require both date bounds")
        minimum_seconds = _date_trigger_seconds(minimum)
        maximum_seconds = _date_trigger_seconds(maximum)
        if minimum_seconds > maximum_seconds:
            raise ValueError("Date trigger minimum must not be later than maximum")
        return type_name, "", minimum_seconds, maximum_seconds

    validate_typed_arguments("zeit", (minimum, maximum))
    for value in (minimum, maximum):
        if value == "":
            continue
        number = Decimal(value)
        if number % 60:
            raise ValueError("Time triggers use whole-minute values")
    return type_name, "", minimum, maximum


def _date_trigger_seconds(value):
    """Convert a Berlin local date-time into seconds from the UTC trigger epoch."""
    parsed = None
    for date_format in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            parsed = datetime.strptime(value, date_format)
            break
        except (TypeError, ValueError):
            continue
    if parsed is None:
        raise ValueError("Date triggers require valid local date-time values")

    instants = set()
    for fold in (0, 1):
        local = parsed.replace(tzinfo=_BERLIN_TIMEZONE, fold=fold)
        instant = local.astimezone(timezone.utc)
        if instant.astimezone(_BERLIN_TIMEZONE).replace(tzinfo=None) == parsed:
            instants.add(instant)
    if not instants:
        raise ValueError("Date triggers cannot use nonexistent local times")

    earliest = min(instants)
    return int((earliest - _TRIGGER_EPOCH).total_seconds())


def display_date_trigger(value, date_format="%Y-%m-%dT%H:%M"):
    """Render UTC-2000 date-trigger seconds as Berlin local wall time."""
    instant = _TRIGGER_EPOCH + timedelta(seconds=int(value))
    return instant.astimezone(_BERLIN_TIMEZONE).strftime(date_format)
