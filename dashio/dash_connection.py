"""
MIT License

Copyright (c) 2020 DashIO-Connect

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
from __future__ import annotations

import json
import logging
import socket
import ssl
import threading
import time

import paho.mqtt.client as mqtt
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.properties import Properties
import shortuuid
import zmq

from .constants import CONNECTION_PUB_URL
from .device_certificates import DeviceCertificates
from .iotcontrol.enums import ConnectionState

logger = logging.getLogger(__name__)

MAX_BATCH_LENGTH = 4096  # A batch is published before it would grow past this, as in the DashIO firmware.
RECONNECT_MAX_DELAY = 900  # The longest wait in seconds between attempts to connect to the Dash server.
CERT_RECONNECT_MAX_DELAY = 3600  # The same with a device certificate, which may have been revoked.
REFUSED_RETRY_MIN = 10.0  # Seconds before logging in again after the broker refused the control topic, doubling.
ALWAYS_PUBLISHED = (b"TGRPH", b"LOG", b"MAP")  # The Dash server keeps their history, so they're sent with no app watching.
MAX_PENDING_ANNOUNCES = 100  # Requests to the server, such as STE, kept during a planned disconnect.
CHECK_READ_TIMEOUT = 3.0  # Seconds to wait for the server to refuse a certificate after the TLS handshake.
DISCONNECT_TIMEOUT = 5.0  # Seconds disconnect() waits for the connection thread to publish what's waiting.


class DashControl():
    """Class to stare dash connection info
    """

    def get_state(self) -> str:
        """Not used by this class as its a CFG only control
        """
        return ""

    def get_cfg(self, data: list) -> str:
        """Returns the CFG info for the Dash connection. Called by iotdashboard app

        Parameters
        ----------
        data:
            List sent by dashboard app.

        Returns
        -------
        str
            The CFG string
        """
        try:
            # num_columns = data[3]
            dashboard_id = data[2]
        except IndexError:
            return ""
        cfg_str = f"\tCFG\t{dashboard_id}\t" + self.ctrl_type + "\t" + json.dumps(self._cfg) + "\n"
        return cfg_str

    def get_cfg64(self, data: list) -> dict:
        """Returns the CFG dict for this TCP control

        Returns
        -------
        dict
            The CFG string for this control
        """
        return self._cfg

    def __init__(self, control_id, username="", servername=""):
        self.ctrl_type = "DASHIO"
        self._cfg = {}
        self._cfg["controlID"] = control_id
        self.control_id = control_id
        self.username = username
        self.servername = servername

    @property
    def username(self) -> str:
        """username

        Returns
        -------
        str
            The username for the current connection
        """
        return self._cfg["userName"]

    @username.setter
    def username(self, val: str):
        self._cfg["userName"] = val

    @property
    def servername(self) -> str:
        """servername

        Returns
        -------
        str
            The servername for the current connection
        """
        return self._cfg["hostURL"]

    @servername.setter
    def servername(self, val: str):
        self._cfg["hostURL"] = val


def server_tls_context() -> ssl.SSLContext:
    """TLS 1.2 or later, checking the Dash server's certificate and host name against the system's CAs.

    A context rather than tls_set(tls_version=ssl.PROTOCOL_TLSv1_2): Python built with OpenSSL 4 has no
    PROTOCOL_TLSv1_2."""
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


class DashConnection(threading.Thread):
    """Setups and manages a connection thread to the Dash Server.

    Attributes
    ----------
    dash_control : Dash
        A Dash control

    Methods
    -------
    add_device(Device) :
        add a Device to the connection
    set_connection(username, password):
        change the connection username and password
    close() :
        close the connection
    """

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if not reason_code.is_failure:
            self.connection_state = ConnectionState.CONNECTED
            self._check_wait = 0.0
            if self._certificate_login and self._certificates is not None:
                self._certificates.logged_in()
                # The certificate has worked, so the password is never used again.
                self.password = ""
            for device_id in self._device_id_list:
                control_topic = f"{self._prefix}/{device_id}/control"
                result, mid = self._dash_c.subscribe(control_topic, 0)
                if result == mqtt.MQTT_ERR_SUCCESS:
                    self._subscribing_topics[mid] = control_topic
            for device_id in self._device_id_rx_list:
                data_topic = f"{self._prefix}/{device_id}/data"
                result, mid = self._dash_c.subscribe(data_topic, 0)
            for device_id in self._device_id_list:
                self._send_online_state(device_id, "ONLINE")
            logger.debug("connected OK")
        else:
            # paho retries, waiting twice as long after each failure.
            logger.warning("The Dash server refused the connection: %s", reason_code)

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        logger.debug("disconnecting reason  %s", reason_code)
        if self._certificate_login and self._certificates is not None and self.connection_state == ConnectionState.CONNECTING:
            # Dropped before CONNACK: the server refused the certificate after the TLS handshake.
            self._certificates.login_refused()
        self.connection_state = ConnectionState.DISCONNECTED
        if self._certificates is not None:
            self._certificates.connection_lost()
        # No app is watching until it sends CONNECT again.
        with self._app_lock:
            for device_id in self._app_seen:
                logger.debug("DASH app inactive for %s", device_id)
            self._app_seen.clear()

    def _on_message(self, client, obj, msg):
        data = str(msg.payload, "utf-8").strip()
        logger.debug("DASH Rx ←\n%s", data)
        topic = msg.topic.split('/')
        if len(topic) == 3 and topic[2] == "control":
            self._app_message(topic[1], data)
        self.tx_zmq_pub.send_multipart([msg.payload, self._b_zmq_connection_uuid])

    def _app_message(self, device_id: str, data: str):
        """A Dash app watching device_id sends it CONNECT about once a minute, and WHO when it opens."""
        for line in data.split("\n"):
            fields = line.strip("\t\r").split("\t")
            if fields[0] == "WHO" or (len(fields) > 1 and fields[1] == "CONNECT"):
                with self._app_lock:
                    if device_id not in self._app_seen:
                        logger.debug("DASH app active for %s", device_id)
                    self._app_seen[device_id] = time.monotonic()
                return

    def app_active(self, device_id: str) -> bool:
        """Whether a Dash app is watching device_id: it sent CONNECT or WHO within app_timeout seconds."""
        if self.app_timeout <= 0:
            return self.connection_state == ConnectionState.CONNECTED
        with self._app_lock:
            seen = self._app_seen.get(device_id)
        return seen is not None and time.monotonic() - seen < self.app_timeout

    def _expire_apps(self):
        now = time.monotonic()
        with self._app_lock:
            expired = [device_id for device_id, seen in self._app_seen.items() if now - seen >= self.app_timeout]
            for device_id in expired:
                del self._app_seen[device_id]
                logger.debug("DASH app inactive for %s", device_id)

    def _on_subscribe(self, client, userdata, mid, reason_codes, properties):
        logger.debug("Subscribed: %s %s", str(mid), str(reason_codes))
        topic = self._subscribing_topics.pop(mid, None)
        if reason_codes[0].is_failure:
            if topic is not None and self._certificate_login and self._certificates is not None:
                # The login has no rows for this prefix: a move the server never made, or rows removed.
                logger.warning("The Dash server refused the control topic %s", topic)
                if not self._certificates.installation.topic_refused():
                    self._subscription_refused = True  # Nowhere to go back to: try again later.
            return
        logger.debug("On sub: %s", topic)
        if topic is not None:
            self._refused_wait = 0.0
            device_id = topic.split('/')[1]
            self._send_dash_announce(device_id)
            if self._certificates is not None:
                self._certificates.connection_ready(self._certificate_login)

    def _on_log(self, client, obj, level, string):
        logger.debug(string)

    def add_device(self, device):
        """Add a Device to the connection

        Parameters
        ----------
            device (Device):
                The Device to add.
        """
        if device.device_id not in self._device_id_list:
            certificates = getattr(device, "certificates", None)
            if self._device_id_list and (certificates is not None or self._certificates is not None):
                # A certificate is one device's login.
                raise ValueError("A DashConnection logging in with a device certificate has one device")
            if certificates is not None:
                self._certificates = certificates
                certificates.installation.owner = self.username
            self._device_id_list.append(device.device_id)
            device.register_connection(self)
            if self.connection_state == ConnectionState.CONNECTED:
                control_topic = f"{self._prefix}/{device.device_id}/control"
                result, mid = self._dash_c.subscribe(control_topic, 0)
                if result == mqtt.MQTT_ERR_SUCCESS:
                    self._subscribing_topics[mid] = control_topic
                self._send_online_state(device.device_id, "ONLINE")

    def _add_device_rx(self, msg_dict):
        """Connect to another device"""
        device_id = msg_dict["deviceID"]
        logger.debug("DASH DEVICE CONNECT: %s", device_id)
        if device_id not in self._device_id_rx_list:
            self._device_id_rx_list.append(device_id)
            data_topic = f"{self._prefix}/{device_id}/data"
            self._dash_c.subscribe(data_topic, 0)

    def _del_device_rx(self, msg_dict):
        device_id = msg_dict["deviceID"]
        if device_id in self._device_id_rx_list:
            data_topic = f"{self._prefix}/{device_id}/data"
            self._dash_c.unsubscribe(data_topic)
            logger.debug("DASH DEVICE_DISCONNECT: %s", device_id)
            del self._device_id_rx_list[device_id]

    def _send_dash_announce(self, device_id: str):
        """Ask the device to announce itself, then to send its store's timestamp request, if it has a store."""
        for msg_type in ('send_announce', 'send_store_request'):
            msg = {
                'msgType': msg_type,
                'connectionUUID': self.zmq_connection_uuid,
                'deviceID': device_id,
                'certificateLogin': self._certificate_login  # A device in an installation reports its role.
            }
            logger.debug("DASH SEND ANNOUNCE: %s", msg)
            self.tx_zmq_pub.send_multipart([b"COMMAND", json.dumps(msg).encode()])

    def _queue_publish(self, topic: str, payload: str, qos: int):
        """Publish payload, batched with other messages for the same topic for batch_delay seconds."""
        if self.batch_delay <= 0:
            logger.debug("DASH Tx →\n%s", payload.rstrip())
            self._dash_c.publish(topic, payload, qos=qos)
            return
        with self._batch_lock:
            pending, pending_qos = self._batch.pop(topic, ("", 0))
            if pending and len(pending) + len(payload) > MAX_BATCH_LENGTH:
                logger.debug("DASH Tx →\n%s", pending.rstrip())
                self._dash_c.publish(topic, pending, qos=pending_qos)
                pending, pending_qos = "", 0
            if not self._batch:
                self._batch_start = time.monotonic()
            self._batch[topic] = (pending + payload, max(pending_qos, qos))

    def _flush_batch(self, force: bool = False):
        """Publish the batched messages, once they have waited batch_delay seconds, or straight away if force."""
        with self._batch_lock:
            if not self._batch or (not force and time.monotonic() - self._batch_start < self.batch_delay):
                return
            batch, self._batch = self._batch, {}
        for topic, (payload, qos) in batch.items():
            logger.debug("DASH Tx →\n%s", payload.rstrip())
            self._dash_c.publish(topic, payload, qos=qos)

    def _send_online_state(self, device_id: str, state: str):
        """Publish ONLINE or OFFLINE for device_id to its data topic."""
        return self._dash_c.publish(f"{self._prefix}/{device_id}/data", f"\t{device_id}\t{state}\n", qos=1)

    def _set_will(self):
        """Set the MQTT Last Will and Testament: the Dash server publishes OFFLINE if the connection is lost.

        An MQTT connection has a single will on a single topic, so it is for the first device on the connection.
        The will is fixed when connecting, so devices added later aren't included. close() sends OFFLINE for
        every device.
        """
        if not self._device_id_list:
            self._dash_c.will_clear()
            return
        device_id = self._device_id_list[0]
        properties = None
        if self.offline_delay > 0:
            properties = Properties(PacketTypes.WILLMESSAGE)
            properties.WillDelayInterval = self.offline_delay
        self._dash_c.will_set(f"{self._prefix}/{device_id}/data", f"\t{device_id}\tOFFLINE\n", qos=1, retain=False, properties=properties)

    def connect(self):
        """Connect to the Dash server, e.g. with auto_connect=False or after disconnect().

        The connection thread connects straight away. If the connection fails or is lost, it tries again, waiting
        twice as long after each failure, up to RECONNECT_MAX_DELAY seconds, until it logs in or disconnect() is
        called.
        """
        self._planned_disconnect = False
        if self.connection_state == ConnectionState.DISCONNECTED:
            self._connect_at = time.monotonic()

    def disconnect(self):
        """Send OFFLINE for every device and disconnect from the Dash server, until connect() is called.

        For devices that only connect now and then, e.g. to save power on an LTE connection. Messages the devices
        have already sent are published first, e.g. a reply to the server sent just before its SAF END. While
        disconnected, the devices' messages aren't sent or kept: a device with a DashStore sends the server the
        history it missed when it connects again, and the Dash app gets current values from the device.
        """
        self._connect_at = None
        if self.connection_state == ConnectionState.CONNECTED and self.is_alive() and threading.current_thread() is not self:
            # The connection thread publishes what's waiting in its socket, then disconnects.
            done = threading.Event()
            self._disconnect_requests.append(done)
            if done.wait(timeout=DISCONNECT_TIMEOUT):
                return
        self._disconnect_now()

    def _disconnect_now(self):
        self._planned_disconnect = True
        self._connect_at = None
        if self.connection_state == ConnectionState.CONNECTED:
            self._flush_batch(force=True)
            messages = [self._send_online_state(device_id, "OFFLINE") for device_id in self._device_id_list]
            for message in messages:
                try:
                    message.wait_for_publish(timeout=2.0)
                except (RuntimeError, ValueError) as error:
                    logger.debug("OFFLINE not sent: %s", error)
        # A normal disconnect, so the server doesn't also publish the will.
        self._dash_c.disconnect()
        if threading.current_thread() is not self._dash_c._thread:
            self._loop_stop()
        self.connection_state = ConnectionState.DISCONNECTED

    def _connect(self):
        """Start paho's network thread, which connects and reconnects if the connection fails or is lost."""
        certificates = self._certificates
        use_certificate = certificates is not None and certificates.use_certificate()
        tls_context = None
        if use_certificate:
            try:
                tls_context = self._certificate_tls_context()
            except Exception as error:  # pylint: disable=broad-except
                # Not the server's refusal: e.g. the key's passphrase isn't available. Try again later.
                logger.error("The device certificate can't be loaded: %s", error)
                self._try_again_later()
                return
        if certificates is not None and tls_context is not None and certificates.needs_check():
            result = self._check_certificate(tls_context)
            if result == "refused":
                certificates.refused()
                use_certificate = certificates.use_certificate()
                tls_context = None
                if use_certificate:
                    try:
                        tls_context = self._certificate_tls_context()  # Rolled back to the previous certificate.
                    except Exception as error:  # pylint: disable=broad-except
                        logger.error("The device certificate can't be loaded: %s", error)
                        self._try_again_later()
                        return
            elif result == "failed":
                self._try_again_later()
                return
        if use_certificate:
            # The topics are under the installation's account, or the owner's username. The password isn't needed.
            installation = certificates.installation
            installation.owner = self.username
            self._prefix = installation.topic_prefix(self.username)
            if not self._prefix:
                logger.warning("Not connecting to the Dash server without a username")
                return
        elif certificates is not None and certificates.installation.in_installation():
            # An installation account has no password, and the owner's password can't use its topics.
            logger.warning("Not connecting to the Dash server: the device is in an installation, and can't use its certificate")
            self._try_again_later()
            return
        elif not self.username or not self.password:
            logger.warning("Not connecting to the Dash server without a username and password")
            return
        else:
            self._prefix = self.username
        logger.debug("Connecting%s..", " with the device certificate" if use_certificate else "")
        self._use_client(tls_context)
        self._set_will()
        properties = None
        if self.offline_delay > 0:
            # The server only waits the will delay if it keeps the session that long.
            properties = Properties(PacketTypes.CONNECT)
            properties.SessionExpiryInterval = self.offline_delay
        if not use_certificate:
            self._dash_c.username_pw_set(self.username, self.password)
        port = self.cert_port if use_certificate else self.port
        self._dash_c.connect_async(self.host, port, properties=properties)
        if self.connection_state == ConnectionState.DISCONNECTED:
            self.connection_state = ConnectionState.CONNECTING
        # Start the network loop only once a host is set, otherwise paho's thread dies with "Invalid host".
        self._loop_start()

    def _certificate_tls_context(self) -> ssl.SSLContext:
        """TLS for port 8885: check the server against the DashIO Server CA, and present the device's certificate."""
        certificates = self._certificates
        if certificates is None:
            raise ValueError("No device certificate")
        context = ssl.create_default_context(cafile=certificates.ca_path)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(certificates.cert_path, certificates.key_path, password=certificates.key_passphrase())
        return context

    def _try_again_later(self):
        """Connect again later, waiting twice as long each time, e.g. when the server can't be reached."""
        self._check_wait = min(max(self._check_wait * 2, 1.0), RECONNECT_MAX_DELAY)
        self._connect_at = time.monotonic() + self._check_wait
        if self.connection_state == ConnectionState.DISCONNECTED:
            self.connection_state = ConnectionState.CONNECTING

    def _check_certificate(self, context: ssl.SSLContext) -> str:
        """Check that the server accepts a certificate that hasn't been used to log in yet.

        With TLS 1.3 the server refuses a client certificate after the handshake, with an alert that paho only
        reports as a lost connection, so a refusal couldn't be told from a network failure. Returns "accepted",
        "refused", or "failed" when the server couldn't be reached.
        """
        try:
            with socket.create_connection((self.host, self.cert_port), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=self.host) as tls:
                    tls.settimeout(CHECK_READ_TIMEOUT)
                    try:
                        data = tls.recv(1)
                    except (socket.timeout, TimeoutError):
                        return "accepted"  # The server is waiting for an MQTT CONNECT.
                    return "accepted" if data else "refused"
        except ssl.SSLCertVerificationError as error:
            logger.warning("The Dash server's certificate isn't valid: %s", error)
            return "failed"
        except ssl.SSLError as error:
            logger.debug("Device certificate refused: %s", error)
            return "refused"
        except OSError as error:
            logger.debug("Device certificate check failed: %s", error)
            return "failed"

    def _new_client(self, client_id: str = "", tls_context: ssl.SSLContext | None = None) -> mqtt.Client:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, protocol=mqtt.MQTTv5)  # type: ignore
        client.on_message = self._on_message
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect  # type: ignore
        client.on_subscribe = self._on_subscribe
        if tls_context is not None:
            client.tls_set_context(tls_context)
        elif self.use_ssl:
            client.tls_set_context(server_tls_context())
        # A device whose certificate is refused waits up to an hour between attempts.
        client.reconnect_delay_set(1, CERT_RECONNECT_MAX_DELAY if tls_context is not None else RECONNECT_MAX_DELAY)
        return client

    def _loop_start(self):
        """Start paho's network thread."""
        with self._loop_lock:
            self._dash_c.loop_start()

    def _loop_stop(self):
        """Stop paho's network thread, and wait for it to finish. Not from paho's own thread."""
        with self._loop_lock:
            self._dash_c.loop_stop()

    def _use_client(self, tls_context: ssl.SSLContext | None):
        """Make a new MQTT client when changing between the password and the certificate login. The broker sets a
        certificate login's client ID to d-<device id>, and refuses a password login whose client ID starts with d-."""
        if tls_context is None and not self._certificate_login:
            return
        self._loop_stop()
        if tls_context is not None:
            self._dash_c = self._new_client(f"d-{self._device_id_list[0]}", tls_context)
        else:
            self._dash_c = self._new_client()
        self._certificate_login = tls_context is not None

    def _login_again(self):
        """Disconnect and connect again, e.g. with a new certificate."""
        self._dash_c.disconnect()
        self._loop_stop()
        self.connection_state = ConnectionState.DISCONNECTED
        if self._certificates is not None:
            self._certificates.connection_lost()
        self._connect_at = time.monotonic()

    def set_connection(self, username: str, password: str):
        """Changes the username and password, and connects again with them.

        Parameters
        ----------
        username : str
            username for the server
        password : str
            password for the server
        """
        self.username = username
        self.password = password
        self._planned_disconnect = False
        # Stop paho's network thread, then connect again with the new credentials.
        self._dash_c.disconnect()
        self._loop_stop()
        self.connection_state = ConnectionState.DISCONNECTED
        self._connect_at = time.monotonic()

    def __init__(
        self,
        username="",
        password="",
        host='dash.dashio.io',
        port=8883,
        use_ssl=True,
        context: zmq.Context | None = None,
        offline_delay: int = 10,
        batch_delay: float = 0.05,
        auto_connect: bool = True,
        app_timeout: float = 120,
        cert_port: int = 8885
    ):
        """
        Setups and manages a connection thread to the Dash Server.

        Parameters
        ---------
            host : str
                The server name of the dash host.
            port : int
                Port number to connect to. Defaults to 8883.
            username : str
                username for the dash connection.
            password : str
                password for the dash connection.
            use_ssl : Boolean
                Defaults to True.
            context : zmq.Context, optional
                ZMQ context. Defaults to the shared zmq.Context.instance().
            offline_delay : int, optional
                If the connection is lost, the Dash server publishes OFFLINE for the first device after this many
                seconds, unless the connection is restored first. 0 publishes it straight away. Defaults to 10.
            batch_delay : float, optional
                Messages for the same topic sent within this many seconds are published together, so a device
                updating several controls makes one publish. Alarms are published straight away. 0 publishes each
                message straight away. Defaults to 0.05.
            auto_connect : bool, optional
                Connect when created. False waits for connect(), e.g. for a device that only connects now and then.
                Defaults to True.
            app_timeout : float, optional
                A Dash app watching a device sends it CONNECT through the Dash server about once a minute. Until
                app_timeout seconds pass without one, or WHO, control updates sent to all connections are published
                to the Dash server. While no app is watching they aren't, except TimeGraph, EventLog and Map
                updates, whose history the server keeps. Replies, alarms and announcements are always published.
                0 always publishes control updates. Defaults to 120.
            cert_port : int, optional
                The port for logging in with a device certificate, when the device has DeviceCertificates. Defaults
                to 8885.
        """

        threading.Thread.__init__(self, daemon=True)

        self.context = context or zmq.Context.instance()
        self.connection_state = ConnectionState.DISCONNECTED
        self.zmq_connection_uuid = "DASH:" + shortuuid.uuid()
        self._b_zmq_connection_uuid = self.zmq_connection_uuid.encode('utf-8')
        self._device_id_list = []
        self._device_id_rx_list = []
        self._subscribing_topics = {}
        self.offline_delay = offline_delay
        self.batch_delay = batch_delay
        self.app_timeout = app_timeout
        self._app_seen = {}  # Device ID -> time.monotonic() of the last CONNECT or WHO from a Dash app.
        self._app_lock = threading.Lock()
        self._batch = {}  # Topic -> (messages, qos) waiting to be published.
        self._batch_start = 0.0
        self._batch_lock = threading.Lock()
        # paho's loop_start() stores its network thread before starting it, and loop_stop() joins it, so a stop from
        # another thread (close(), set_connection()) in between raises RuntimeError. They're called under this lock.
        self._loop_lock = threading.Lock()
        self.running = True
        self.username = username
        self.password = password
        self._prefix = username  # The topic prefix of the current login: the username, or an installation account.
        self._subscription_refused = False  # The broker refused a control topic, with no move to go back from.
        self._refused_wait = 0.0
        self.host = host
        self.port = port
        self.cert_port = cert_port
        self.use_ssl = use_ssl
        self._certificates: DeviceCertificates | None = None  # The device's DeviceCertificates, if it has them.
        self._certificate_login = False  # Whether _dash_c logs in with the device certificate.
        self._check_wait = 0.0
        self._dash_c = self._new_client()
        # The connection thread connects a moment after it starts, so the devices added straight after creating
        # the connection are included in the will.
        self.auto_connect = auto_connect
        # A disconnect asked for with disconnect(), or before connect() with auto_connect=False. Unlike a lost
        # connection, the devices' messages are dropped rather than sent when the connection is made.
        self._planned_disconnect = not auto_connect
        self._pending_announces = []  # Announce messages from a planned disconnect, published when connected.
        self._disconnect_requests: list[threading.Event] = []  # disconnect() calls for the connection thread.
        self._connect_at: float | None = time.monotonic() + 1.0 if auto_connect else None
        self.rx_zmq_sub = self.context.socket(zmq.SUB)
        self.start()

    def close(self):
        """Send OFFLINE for every device, then close the connection."""
        self.disconnect()
        self.running = False

    def _dash_command(self, msg_dict: dict):
        logger.debug("TCP CMD: %s", msg_dict)
        if msg_dict['msgType'] == 'connect':
            self._add_device_rx(msg_dict)
        if msg_dict['msgType'] == 'disconnect':
            self._del_device_rx(msg_dict)

    def _receive(self):
        """Receive a message from the devices, and publish it to the Dash server."""
        try:
            [msg_to, data] = self.rx_zmq_sub.recv_multipart()
        except ValueError:
            logger.debug("DASH value error")
            return
        if not data:
            logger.debug("DASH no data error")
            return
        # logger.debug("DASH: %s ,%s", msg_to, data)
        if msg_to == b'COMMAND':
            logger.debug("DASH RX COMMAND")
            self._dash_command(json.loads(data))
            return
        if self.connection_state != ConnectionState.CONNECTED:
            # Disconnected on purpose: don't keep a backlog to publish on reconnecting. Requests to the
            # server, such as STE, are kept. WHO and the SDU timestamp request are sent on connecting anyway.
            fields = data.split(b'\t')
            if msg_to == b"ANNOUNCE" and len(fields) > 2 and fields[2] not in (b"WHO", b"DATA"):
                self._pending_announces = self._pending_announces[-(MAX_PENDING_ANNOUNCES - 1):] + [data]
            return
        msg_l = data.split(b'\t')
        try:
            device_id = msg_l[1].decode().strip()
        except IndexError:
            return
        control_type = msg_l[2] if len(msg_l) > 2 else b""
        if control_type == b'ALM':
            # Each alarm is a push notification, so it's published straight away.
            logger.debug("DASH Tx →\n%s", data.decode().rstrip())
            self._dash_c.publish(f"{self._prefix}/{device_id}/alarm", data.decode(), qos=0)
        elif msg_to == b"ANNOUNCE":
            self._queue_publish(f"{self._prefix}/{device_id}/announce", data.decode(), 1)
        elif msg_to == b"ALL" and control_type not in ALWAYS_PUBLISHED and not self.app_active(device_id):
            return  # No Dash app is watching the device.
        else:
            self._queue_publish(f"{self._prefix}/{device_id}/data", data.decode(), 0)

    def run(self):
        self.tx_zmq_pub = self.context.socket(zmq.PUB)
        self.tx_zmq_pub.bind(CONNECTION_PUB_URL.format(id=self.zmq_connection_uuid))

        #  Subscribe on ALL, and my connection
        self.rx_zmq_sub.setsockopt_string(zmq.SUBSCRIBE, "ALL")
        self.rx_zmq_sub.setsockopt_string(zmq.SUBSCRIBE, "DASH")
        self.rx_zmq_sub.setsockopt_string(zmq.SUBSCRIBE, "ANNOUNCE")
        self.rx_zmq_sub.setsockopt_string(zmq.SUBSCRIBE, self.zmq_connection_uuid)
        poller = zmq.Poller()
        poller.register(self.rx_zmq_sub, zmq.POLLIN)
        while self.running:
            try:
                socks = dict(poller.poll(10))
            except zmq.error.ContextTerminated:
                break

            if self._disconnect_requests:
                # Publish what the devices have already sent, then disconnect.
                while self.connection_state == ConnectionState.CONNECTED and self.rx_zmq_sub.poll(0):
                    self._receive()
                self._disconnect_now()
                while self._disconnect_requests:
                    self._disconnect_requests.pop().set()
                continue  # socks is out of date.
            if self.rx_zmq_sub in socks and (self.connection_state == ConnectionState.CONNECTED or self._planned_disconnect):
                self._receive()
            if self._pending_announces and self.connection_state == ConnectionState.CONNECTED:
                pending, self._pending_announces = self._pending_announces, []
                for data in pending:
                    device_id = data.split(b'\t')[1].decode().strip()
                    self._queue_publish(f"{self._prefix}/{device_id}/announce", data.decode(), 1)
            self._flush_batch()
            if self.app_timeout > 0:
                self._expire_apps()
            certificates = self._certificates
            if certificates is not None and certificates.take_changed() | certificates.pending_retry_due() | certificates.installation.take_changed():
                # Also when the connection is down, e.g. after the server dropped a revoked certificate: paho would
                # keep retrying with the old login, backing off to an hour (dash#204). After a planned disconnect,
                # connect() uses the new login.
                if not self._planned_disconnect:
                    self._login_again()
            if self._subscription_refused:
                self._subscription_refused = False
                if self.connection_state != ConnectionState.DISCONNECTED and not self._planned_disconnect:
                    self._login_again()
                    self._refused_wait = min(max(self._refused_wait * 2, REFUSED_RETRY_MIN), CERT_RECONNECT_MAX_DELAY)
                    self._connect_at = time.monotonic() + self._refused_wait
            if self._connect_at is not None and time.monotonic() >= self._connect_at:
                self._connect_at = None
                self._connect()

        self._flush_batch(force=True)
        self._loop_stop()
        self.tx_zmq_pub.close()
        self.rx_zmq_sub.close()
