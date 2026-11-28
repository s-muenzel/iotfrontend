"""routes_status.py: Web routes for status and monitoring."""
import json
import logging
import urllib.request
from flask import Blueprint, jsonify, request
import modbus_handler
import mqtt_handler

status_bp = Blueprint('status', __name__)


@status_bp.route('/errors', methods=['GET'])
def get_errors():
    """Read the canonical process-memory error history."""
    return jsonify(entries=mqtt_handler.get_errors())


@status_bp.route('/errors', methods=['POST'])
def add_error():
    """Add a browser or server-side text message to canonical history."""
    payload = request.get_json(silent=True) or {}
    message = payload.get("message") or request.form.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Fehlermeldung darf nicht leer sein"), 400
    entry = mqtt_handler.add_error(message.strip())
    return jsonify(entry=entry), 201


@status_bp.route('/errors/<int:entry_id>/acknowledge', methods=['POST'])
def acknowledge_error(entry_id):
    """Acknowledge one error entry without removing it."""
    entry = mqtt_handler.acknowledge_error(entry_id)
    if entry is None:
        return jsonify(error="Fehlereintrag nicht gefunden"), 404
    return jsonify(entry=entry)


@status_bp.route('/errors/<int:entry_id>/clear', methods=['POST'])
@status_bp.route('/errors/<int:entry_id>', methods=['DELETE'])
def clear_error(entry_id):
    """Clear one error entry."""
    entry = mqtt_handler.clear_error(entry_id)
    if entry is None:
        return jsonify(error="Fehlereintrag nicht gefunden"), 404
    return jsonify(entries=mqtt_handler.get_errors())


@status_bp.route('/status_r')
def status_rollos():
    """Get status of roller shutters from Shelly devices (async).
    
    Returns:
        JSON: Dictionary with roller positions
    """
    result = {
        "rollo_bad": "?",
        "rollo_eva": "?",
        "rollo_sz": "?",
        "rollo_tim": "?",
    }
    
    shelly_devices = {
        "rollo_bad": "http://rollo-bad.ar14.s-muenzel.de/roller/0",
        "rollo_eva": "http://rollo-eva.ar14.s-muenzel.de/roller/0",
        "rollo_sz": "http://rollo-sz.ar14.s-muenzel.de/roller/0",
        "rollo_tim": "http://rollo-tim.ar14.s-muenzel.de/roller/0",
    }
    
    for device_key, url in shelly_devices.items():
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                html = response.read().decode('utf-8')
                roller_stat = json.loads(html)
                result[device_key] = roller_stat["current_pos"]
        except urllib.error.URLError as err:
            logging.debug("URL Error for %s: %s", device_key, err.reason)
    
    return json.dumps(result)


@status_bp.route('/status_g')
def status_garage():
    """Get status of garage door (async).
    
    Returns:
        JSON: Dictionary with garage door status
    """
    result = {"garage_tor": "?"}
    
    try:
        with urllib.request.urlopen("http://192.168.2.97/Status", timeout=5) as response:
            html = response.read().decode('utf-8')
            garage_stat = json.loads(html)
            result["garage_tor"] = garage_stat["Tor"]
    except urllib.error.URLError as err:
        logging.debug("URL Error for garage: %s", err.reason)
    
    return json.dumps(result)


@status_bp.route('/status_l')
def status_lampen():
    """Get status of lamps (async).
    
    Returns:
        JSON: Dictionary with lamp status
    """
    result = {"wz_lampe": "?"}
    
    try:
        with urllib.request.urlopen("http://wz-lampe.ar14.s-muenzel.de/Status", timeout=5) as response:
            html = response.read().decode('utf-8')
            lampe_stat = json.loads(html)
            result["wz_lampe"] = 1 if lampe_stat["An"] else 0
            # if lampe_stat["an"] else "0"
    except urllib.error.URLError as err:
        logging.debug("URL Error for lights: %s", err.reason)
    
    return json.dumps(result)


@status_bp.route('/status_s')
def status_s():
    """Sendet die aktuellen Strom-Werte"""
    
    try:
        # power_data = modbus_handler.get_power_status()
        power_data = mqtt_handler.get_solar_status()
        
        if power_data is None:
            return _error_response("keine Verbindung zum Solaredge")

        return json.dumps(power_data)
    except Exception as err:
        logging.warning("Error in strom(): %s", str(err))
        return _error_response("allgemeiner Fehler")


def _error_response(message):
    """Generate error response HTML.
    
    Args:
        message: Error message to display
        
    Returns:
        str: HTML error page
    """
    mqtt_handler.add_error(message)
    return ('<!DOCTYPE html><html><head><meta charset="UTF-8">'
            '<title>Fehler</title></head>'
            '<body><h1>{}</h1></body></html>'.format(message))
