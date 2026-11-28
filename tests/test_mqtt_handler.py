import unittest
from unittest.mock import MagicMock, patch

from flask import Flask
import mqtt_handler
import routes_status
import routes_actions


class MqttHandlerTests(unittest.TestCase):
    def setUp(self):
        mqtt_handler.error_history.reset_error_history()

    def tearDown(self):
        mqtt_handler.error_history.reset_error_history()

    def test_publish_requires_a_connected_client(self):
        client = MagicMock()
        client.is_connected.return_value = False

        with patch.object(mqtt_handler, "mqtt_client_instance", client):
            with self.assertRaisesRegex(RuntimeError, "not connected"):
                mqtt_handler.publish_message("topic", "payload")

        client.publish.assert_not_called()

    def test_publish_checks_result_and_waits_for_broker_ack(self):
        client = MagicMock()
        client.is_connected.return_value = True
        result = MagicMock()
        result.rc = mqtt_handler.mqtt_client.MQTT_ERR_SUCCESS
        result.mid = 42
        result.is_published.return_value = True
        client.publish.return_value = result

        with patch.object(mqtt_handler, "mqtt_client_instance", client):
            returned = mqtt_handler.publish_message("topic", "payload")

        self.assertIs(returned, result)
        client.publish.assert_called_once_with(
            topic="topic", payload="payload", qos=1
        )
        result.wait_for_publish.assert_called_once_with(
            timeout=mqtt_handler.MQTT_PUBLISH_TIMEOUT
        )

    def test_publish_rejects_non_success_return_code(self):
        client = MagicMock()
        client.is_connected.return_value = True
        result = MagicMock()
        result.rc = mqtt_handler.mqtt_client.MQTT_ERR_NO_CONN
        client.publish.return_value = result

        with patch.object(mqtt_handler, "mqtt_client_instance", client):
            with self.assertRaisesRegex(RuntimeError, "failed with code"):
                mqtt_handler.publish_message("topic", "payload")

        result.wait_for_publish.assert_not_called()

    def test_publish_times_out_without_broker_acknowledgment(self):
        client = MagicMock()
        client.is_connected.return_value = True
        result = MagicMock()
        result.rc = mqtt_handler.mqtt_client.MQTT_ERR_SUCCESS
        result.is_published.return_value = False
        client.publish.return_value = result

        with patch.object(mqtt_handler, "mqtt_client_instance", client):
            with self.assertRaisesRegex(TimeoutError, "not acknowledged"):
                mqtt_handler.publish_message("topic", "payload")

        result.wait_for_publish.assert_called_once_with(
            timeout=mqtt_handler.MQTT_PUBLISH_TIMEOUT
        )

    def test_initialization_uses_async_connection_and_resubscribes(self):
        client = MagicMock()
        client.loop_start.return_value = mqtt_handler.mqtt_client.MQTT_ERR_SUCCESS
        client.subscribe.return_value = (
            mqtt_handler.mqtt_client.MQTT_ERR_SUCCESS, 1
        )
        config = {"mqtt": {"mqttserver": "broker", "mqttport": 1883}}

        with patch.object(mqtt_handler, "mqtt_client_instance", None), \
                patch.object(
                    mqtt_handler.mqtt_client, "Client", return_value=client
                ), \
                patch.object(mqtt_handler.yaml, "safe_load", return_value=config), \
                patch("builtins.open"):
            initialized = mqtt_handler.init_mqtt()
            self.assertIs(mqtt_handler.mqtt_client_instance, client)
            client.connect_async.assert_called_once_with(
                host="broker", port=1883
            )
            client.connect.assert_not_called()
            client.loop_start.assert_called_once()
            client.subscribe.assert_not_called()
            client.on_connect(client, None, None, 0, None)
            self.assertEqual(
                [call.args[0] for call in client.subscribe.call_args_list],
                ["Sensor/Solar/////+", "FEHLER"],
            )

        self.assertIs(initialized, client)

    def test_failed_initialization_clears_global_client(self):
        client = MagicMock()
        client.connect_async.side_effect = OSError("invalid MQTT configuration")
        config = {"mqtt": {"mqttserver": "broker", "mqttport": 1883}}

        with patch.object(mqtt_handler, "mqtt_client_instance", None), \
                patch.object(
                    mqtt_handler.mqtt_client, "Client", return_value=client
                ), \
                patch.object(mqtt_handler.yaml, "safe_load", return_value=config), \
                patch("builtins.open"):
            initialized = mqtt_handler.init_mqtt()

        self.assertIsNone(initialized)
        self.assertIsNone(mqtt_handler.mqtt_client_instance)
        client.connect_async.assert_called_once()
        client.disconnect.assert_called_once()
        client.loop_stop.assert_called_once()

    def test_action_reload_reports_publish_failure(self):
        app = Flask(__name__)
        app.register_blueprint(routes_actions.actions_bp)

        with patch.object(
            routes_actions.mqtt_handler,
            "reload_actions",
            side_effect=RuntimeError("MQTT unavailable")
        ):
            response = app.test_client().get("/reloadaktions")

        self.assertEqual(response.status_code, 502)

    def test_fehlermeldung_topic_adds_text_error(self):
        msg = MagicMock()
        msg.topic = "FEHLER"
        msg.payload = b"Aktivit\xc3\xa4t 7: mqtt fehlgeschlagen"

        mqtt_handler.on_message(None, None, msg)

        entries = mqtt_handler.get_errors()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["message"], "Aktivit\u00e4t 7: mqtt fehlgeschlagen")
        self.assertFalse(entries[0]["acknowledged"])
        self.assertIn("timestamp", entries[0])

    def test_error_history_is_bounded_and_supports_acknowledge_and_clear(self):
        app = Flask(__name__)
        app.register_blueprint(routes_status.status_bp)

        for number in range(12):
            response = app.test_client().post(
                "/errors",
                json={"message": "Error {}".format(number)}
            )
            self.assertEqual(response.status_code, 201)

        entries = mqtt_handler.get_errors()
        self.assertEqual(len(entries), 10)
        self.assertEqual(entries[0]["message"], "Error 11")
        self.assertEqual(entries[-1]["message"], "Error 2")

        entry_id = entries[0]["id"]
        acknowledged = app.test_client().post(
            "/errors/{}/acknowledge".format(entry_id)
        )
        self.assertEqual(acknowledged.status_code, 200)
        entry = mqtt_handler.get_errors()[0]
        self.assertTrue(entry["acknowledged"])

        cleared = app.test_client().post(
            "/errors/{}/clear".format(entry_id)
        )
        self.assertEqual(cleared.status_code, 200)
        self.assertIsNone(next(
            (item for item in mqtt_handler.get_errors()
             if item["id"] == entry_id),
            None,
        ))


if __name__ == "__main__":
    unittest.main()
