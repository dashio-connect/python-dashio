"""DATA ERR 20 (DATA_NOT_SUPPORTED, dash#194): the device tells the app it doesn't support a DATA message or action,
so the app stops waiting at once."""
import os
import tempfile
import time
import unittest

import dashio
from dashio.device_certificates import DeviceCertificates


class Recorder:
    """Stands in for the device's zmq PUB socket."""

    def __init__(self):
        self.sent = []

    def send_multipart(self, parts):
        self.sent.append((parts[0], parts[1].decode()))

    def close(self):
        pass


class TestNotSupported(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.certificates = DeviceCertificates(os.path.join(self.directory.name, "certs"))
        self.device = dashio.Device("TestType", "DEV1", "Test", certificates=self.certificates)
        self.device.tx_zmq_pub.close()
        self.device.tx_zmq_pub = Recorder()

    def tearDown(self):
        self.device.close()
        time.sleep(0.2)
        self.directory.cleanup()

    def send(self, message: str, msg_from: bytes = b"TCP:abc") -> str:
        return self.device._on_message(f"\tDEV1\tDATA\t{message}\n".encode(), msg_from)

    def test_unknown_identifier(self):
        self.assertEqual(self.send('OTA\tREQUEST\t{"size":1000}'), "\tDEV1\tDATA\tOTA\tERR\t20\n")
        self.assertEqual(self.send('MDB\tUPDATE\t{}'), "\tDEV1\tDATA\tMDB\tERR\t20\n")

    def test_unknown_identifier_through_the_dash_server(self):
        """The app's messages through the Dash server are answered too."""
        self.assertEqual(self.send('TTN\tREQUEST\t{}', b"DASH:abc"), "\tDEV1\tDATA\tTTN\tERR\t20\n")

    def test_unknown_crt_action(self):
        self.assertEqual(self.send('CRT\tREQUEST\t{"action":"RENEW"}'), "\tDEV1\tDATA\tCRT\tERR\t20\n")

    def test_unknown_ins_action(self):
        self.assertEqual(self.send('INS\tREQUEST\t{"action":"LIST"}'), "\tDEV1\tDATA\tINS\tERR\t20\n")

    def test_supported_messages_answered_as_before(self):
        self.assertIn("\tCRT\tREQUEST\t", self.send('CRT\tREQUEST\t{"action":"INFO"}'))
        self.assertIn("\tINS\tREQUEST\t", self.send('INS\tREQUEST\t{"action":"INFO"}'))

    def test_without_certificates_crt_is_still_400(self):
        device = dashio.Device("TestType", "DEV2", "Test")
        try:
            reply = device._on_message(b'\tDEV2\tDATA\tCRT\tREQUEST\t{"action":"CSR"}\n', b"TCP:abc")
            self.assertEqual(reply, "\tDEV2\tDATA\tCRT\tERR\t400\n", "400: the device can't use certificates")
        finally:
            device.close()

    def test_never_answered(self):
        """Only REQUEST and UPDATE, so two sides can't send errors back and forth. Never SDU: the server's SDU
        REQUEST comes on the same connection as the app's messages."""
        for message in (
            'OTA\tERR\t13',
            'OTA\tSTATUS\t{}',
            'OTA\tSVR_UPD\t{}',
            'CRT\tSVR_UNKNOWN\t{}',
            'INS\tSVR_UNKNOWN\t{}',
            'SDU\tREQUEST\t{"lines":[]}',
            'SDU\tUPDATE\t{}',
            'XYZ',
        ):
            with self.subTest(message=message):
                self.assertEqual(self.send(message), "")
                self.assertEqual(self.send(message, b"DASH:abc"), "")


if __name__ == '__main__':
    unittest.main()
