"""routes_actions.py: Web routes for action management."""
import logging
from flask import Blueprint, render_template, request, redirect
import database as db
import mqtt_handler
from action_form import (
    ACTIVITY_CATEGORIES,
    ACTION_TYPES,
    CONDITION_TYPES,
    TRIGGER_TYPES,
    TAG_BITS,
    build_type_schemas,
    display_date_trigger,
    validate_activity_action_arguments,
    validate_action_type,
    validate_activity_category,
    validate_condition_type,
    validate_trigger,
    validate_typed_arguments,
)

actions_bp = Blueprint('actions', __name__)


def _get_activity_devices():
    """Return MQTT devices and rooms with recent heating readings."""
    devices = db.get_activity_devices()
    devices.extend(
        [[room, room] for room in db.get_heating_rooms()]
    )
    return devices


@actions_bp.route('/actions')
def actions():
    """Web handler for /actions - List all actions."""
    try:
        logging.debug("/actions")
        activities = db.get_activities()
        return render_template('actions.htm', eintraege=activities)
    except Exception as err:
        logging.warning("Error in actions(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/aktion/add')
def aktion_add():
    """Web handler for /aktion/add - Form to create new action."""
    logging.info("aktion_add")
    try:
        devices = _get_activity_devices()
        triggers = db.get_triggers()
        activity_options = db.get_activity_options()
        action_types = list(ACTION_TYPES)
        condition_types = list(CONDITION_TYPES)
        type_schemas = build_type_schemas(
            action_types + condition_types + list(TRIGGER_TYPES) + triggers,
            activity_options=activity_options,
        )
        
        return render_template(
            'action.htm',
            is_new=True,
            actionname="",
            description="",
            raum="",
            typ="_",
            activity_categories=ACTIVITY_CATEGORIES,
            device="",
            deviceid="",
            devices=devices,
            device_ids={item[1] for item in devices},
            trigger_options=triggers,
            triggers=[("mqtt", "", "", "")],
            actions=[("", "", "")],
            conditions=[("", "", "")],
            action_types=action_types,
            condition_types=condition_types,
            tag_values=TAG_BITS,
            type_schemas=type_schemas
        )
    except Exception as err:
        logging.warning("Error in aktion_add(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/addaktion', methods=["GET"])
def add_aktion():
    """Web handler for /addaktion - Create new action from form data."""
    logging.info("addaktion")
    
    try:
        a_name = request.values.get("a_name", "")
        a_desc = request.values.get("a_desc", "")
        raum = request.values.get("raum", "")
        activity_type = request.values.get("typ", "_")
        a_dev = request.values.get("a_dev", "")
        
        t_topic = request.values.get("t_topic", "")
        t_min = request.values.get("t_min", "")
        t_max = request.values.get("t_max", "")
        
        ak_typ = request.values.get("ak_typ", "")
        ak_arg1 = request.values.get("ak_arg1", "")
        ak_arg2 = request.values.get("ak_arg2", "")
        
        c_typ = request.values.get("c_typ", "")
        c_arg1 = request.values.get("c_arg1", "")
        c_arg2 = request.values.get("c_arg2", "")
        
        validate_action_type(ak_typ)
        validate_activity_category(activity_type)
        if ak_typ == "activity":
            activity_options = db.get_activity_options()
            validate_activity_action_arguments(
                (ak_arg1, ak_arg2),
                [activity_id for activity_id, _ in activity_options],
            )
        else:
            validate_typed_arguments(ak_typ, (ak_arg1, ak_arg2))
        trigger = validate_trigger("mqtt", t_topic, t_min, t_max)
        validate_condition_type(c_typ)
        validate_typed_arguments(c_typ, (c_arg1, c_arg2))
        new_id = db.get_next_activity_id()
        logging.info("New Activity ID is %d", new_id)
        
        if c_typ in ("tag", "garage_status"):
            c_arg2 = "0"
        if db.save_activity(
                new_id, a_name, a_dev, a_desc,
                [trigger],
                [(ak_typ, ak_arg1, ak_arg2)],
                [(c_typ, c_arg1, c_arg2)], create=True,
                raum=raum, typ=activity_type):
            return redirect("/actions", code=307)
        else:
            return _error_response("Fehler beim Erstellen der Aktion")
    except ValueError as err:
        return _error_response(str(err), status=400)
    except Exception as err:
        logging.warning("Error in add_aktion(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/save_activity', methods=["POST"])
def save_activity():
    """Create or update an activity and all of its related records."""
    action_id = request.form.get("actionid", "").strip()
    name = request.form.get("a_name", "").strip()
    description = request.form.get("a_desc", "")
    raum = request.form.get("raum", "")
    activity_type = request.form.get("typ", "_")
    device_id = request.form.get("a_dev", "")

    try:
        if not name:
            raise ValueError("Regelname darf nicht leer sein")
        validate_activity_category(activity_type)

        trigger_rows = _form_rows(
            "trigger_topic", "trigger_min", "trigger_max"
        )
        trigger_types = request.form.getlist("trigger_type")
        if not trigger_types:
            trigger_types = ["mqtt"] * len(trigger_rows)
        if len(trigger_types) != len(trigger_rows):
            raise ValueError("Unvollständige Regel-Daten")
        trigger_rows = [
            validate_trigger(trigger_type, topic, minimum, maximum)
            for trigger_type, (topic, minimum, maximum) in
            zip(trigger_types, trigger_rows)
        ]
        action_rows = _form_rows(
            "action_type", "action_arg1", "action_arg2"
        )
        condition_rows = _form_rows(
            "condition_type", "condition_min", "condition_max"
        )
        if len(trigger_rows) != 1 or not action_rows or not condition_rows:
            raise ValueError(
                "Genau ein Trigger sowie mindestens eine Aktion und "
                "eine Bedingung sind erforderlich"
            )

        activity_ids = None
        for action_type, arg1, arg2 in action_rows:
            validate_action_type(action_type)
            if action_type == "activity":
                if activity_ids is None:
                    activity_ids = [
                        activity_id
                        for activity_id, _ in db.get_activity_options()
                    ]
                validate_activity_action_arguments(
                    (arg1, arg2), activity_ids
                )
            else:
                validate_typed_arguments(action_type, (arg1, arg2))

        for condition_type, arg1, arg2 in condition_rows:
            validate_condition_type(condition_type)
            validate_typed_arguments(condition_type, (arg1, arg2))
        condition_rows = [
            (
                condition_type,
                arg1,
                "0" if condition_type in ("tag", "garage_status") else arg2,
            )
            for condition_type, arg1, arg2 in condition_rows
        ]

        is_new = not action_id
        if is_new:
            action_id = db.get_next_activity_id()
        else:
            action_id = int(action_id)

        if db.save_activity(
                action_id, name, device_id, description,
                trigger_rows, action_rows, condition_rows, create=is_new,
                raum=raum, typ=activity_type):
            reload_error = _reload_actions_or_error()
            if reload_error is not None:
                return reload_error
            destination = "/actions"
            return redirect(destination, code=303)
        return _error_response("Fehler beim Speichern der Regel")
    except ValueError as err:
        return _error_response(str(err), status=400)
    except Exception as err:
        logging.warning("Error in save_activity(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/aktion/SchalteUm/<int:action_id>')
def aktion_schalte_an_aus(action_id):
    """Web handler for /aktion/SchalteUm/<id> - Toggle action status."""
    logging.info("/aktion/SchalteUm/action_id: %d", action_id)
    
    try:
        if db.update_activity_status(action_id):
            reload_error = _reload_actions_or_error()
            if reload_error is not None:
                return reload_error
            return redirect("/actions", code=307)
        else:
            return _error_response("Fehler beim Aktualisieren der Aktion")
    except Exception as err:
        logging.warning("Error in aktion_schalte_an_aus(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/aktiondelete', methods=["GET"])
def aktion_delete():
    """Web handler for /aktiondelete - Delete an action."""
    logging.debug("aktiondelete")
    action_id = request.values.get("actionid", -1)
    logging.info("Bestätige Löschen der Aktion: %s", action_id)
    
    try:
        if db.delete_activity(int(action_id)):
            reload_error = _reload_actions_or_error()
            if reload_error is not None:
                return reload_error
            return redirect("/actions", code=307)
        else:
            return _error_response("Fehler beim Löschen der Aktion")
    except Exception as err:
        logging.warning("Error in aktion_delete(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/action/<int:action_id>')
def action(action_id):
    """Web handler for /action/<id> - Show action details."""
    logging.debug("/action, action_id: %d", action_id)
    
    try:
        details = db.get_activity_details(action_id)
        devices = _get_activity_devices()
        activity_options = db.get_activity_options()
        triggers = [
            [
                trigger[0], trigger[1],
                display_date_trigger(trigger[2]),
                display_date_trigger(trigger[3]),
                *trigger[4:],
            ] if trigger[0] == "date" else trigger
            for trigger in details['trigger']
        ]
        type_schemas = build_type_schemas(
            list(ACTION_TYPES) + list(CONDITION_TYPES) +
            list(TRIGGER_TYPES) +
            details['cond_liste'] +
            [item[1] for item in triggers if item[0] == "mqtt"] +
            [item[0] for item in details['actions']],
            activity_options=activity_options,
        )
        
        return render_template(
            'action.htm',
            is_new=False,
            device=details['geraetname'],
            deviceid=details['devicename'],
            trigger_options=details['trigger_liste'],
            triggers=triggers,
            condition_types=CONDITION_TYPES,
            conditions=details['conditions'],
            raum=details['raum'],
            typ=details['typ'],
            activity_categories=ACTIVITY_CATEGORIES,
            action_types=ACTION_TYPES,
            actions=details['actions'],
            actionid=action_id,
            actionname=details['actionname'],
            description=details['description'],
            devices=devices,
            device_ids={item[1] for item in devices},
            tag_values=TAG_BITS,
            type_schemas=type_schemas
        )
    except Exception as err:
        logging.warning("Error in action(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/update_activity', methods=["POST"])
def update_activity():
    """Update an activity's name, description, or assigned device."""
    action_id = request.form.get("actionid", "")
    name = request.form.get("a_name", "").strip()
    description = request.form.get("a_desc", "")
    device_id = request.form.get("a_dev", "")
    raum = request.form.get("raum")
    activity_type = request.form.get("typ")

    if not name:
        return _error_response("Regelname darf nicht leer sein", status=400)

    try:
        if activity_type is not None:
            validate_activity_category(activity_type)
        action_id = int(action_id)
        if db.update_activity_details(
                action_id, name, description, device_id, raum, activity_type):
            return redirect("/action/{}".format(action_id), code=303)
        return _error_response("Fehler beim Aktualisieren der Regel")
    except ValueError as err:
        return _error_response(str(err), status=400)
    except Exception as err:
        logging.warning("Error in update_activity(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/delete_condition', methods=["GET"])
def delete_condition():
    """Web handler for /delete_condition - Delete a condition."""
    lfdnr = request.values.get("lfdnr", -1)
    logging.info("Lösche Bedingung %s", lfdnr)
    
    try:
        local_id = db.delete_condition(int(lfdnr))
        if local_id != -1:
            return redirect("/action/{}".format(local_id), code=307)
        else:
            return _error_response("Fehler beim Löschen der Bedingung")
    except Exception as err:
        logging.warning("Error in delete_condition(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/add_condition', methods=["GET"])
def add_condition():
    """Web handler for /add_condition - Add a new condition."""
    logging.debug("add_condition")
    arg0 = request.values.get("a0", "")
    arg1 = request.values.get("a1", "")
    arg2 = request.values.get("a2", "")
    action_id = request.values.get("actionid", "")
    
    logging.info("adding condition: a0=%s a1=%s a2=%s id=%s", arg0, arg1, arg2, action_id)
    
    try:
        validate_condition_type(arg0)
        validate_typed_arguments(arg0, (arg1, arg2))
        if db.add_condition(int(action_id), arg0, arg1, arg2):
            return redirect("/action/{}".format(action_id), code=307)
        else:
            return _error_response("Fehler beim Hinzufügen der Bedingung")
    except ValueError as err:
        return _error_response(str(err), status=400)
    except Exception as err:
        logging.warning("Error in add_condition(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/submitchange', methods=["GET"])
def submitchange():
    """Web handler for /submitchange - Update action/trigger/condition."""
    arg0 = request.values.get("a0", "")
    arg1 = request.values.get("a1", "")
    arg2 = request.values.get("a2", "")
    typ = request.values.get("typ", "fehler")
    lfdnr = request.values.get("lfdnr", -1)
    action_id = request.values.get("actionid", -1)
    
    logging.info("change of %s: %s %s %s", typ, arg0, arg1, arg2)
    
    if arg0 == "tag" and arg2 == "": # für typ "tag" ist arg2 leer - muss aber als 0 in die Datenbank geschrieben werden
        arg2 = 0
    try:
        if typ in ("condition", "action"):
            if typ == "condition":
                validate_condition_type(arg0)
            else:
                validate_action_type(arg0)
            validate_typed_arguments(arg0, (arg1, arg2))
        if db.update_record(typ, arg0, arg1, arg2, int(lfdnr)):
            return redirect("/action/{}".format(action_id), code=307)
        else:
            return _error_response("Fehler beim Aktualisieren")
    except ValueError as err:
        return _error_response(str(err), status=400)
    except Exception as err:
        logging.warning("Error in submitchange(): %s", str(err))
        return _error_response("allgemeiner Fehler")


@actions_bp.route('/reloadaktions')
def reload_aktions():
    """Web handler for /reloadaktions - Reload actions."""
    logging.info("reloadaktions")
    reload_error = _reload_actions_or_error()
    if reload_error is not None:
        return reload_error
    return redirect("/actions", code=307)


def _reload_actions_or_error():
    """Request an action reload and return an error response if publishing fails."""
    try:
        mqtt_handler.reload_actions()
    except Exception:
        logging.exception("Error publishing action reload request")
        return _error_response(
            "Aktionen konnten nicht neu geladen werden.", status=502
        )
    return None


def _error_response(message, status=200):
    """Generate error response HTML.
    
    Args:
        message: Error message to display
        
    Returns:
        tuple: HTML error page and HTTP status
    """
    mqtt_handler.add_error(message)
    response = ('<!DOCTYPE html><html><head><meta charset="UTF-8">'
                '<title>Fehler</title></head>'
                '<body><h1>{}</h1></body></html>'.format(message))
    return response, status


def _form_rows(*field_names):
    """Read parallel repeated form fields as rows in their submitted order."""
    columns = [request.form.getlist(name) for name in field_names]
    if len({len(column) for column in columns}) > 1:
        raise ValueError("Unvollständige Regel-Daten")
    return list(zip(*columns))
