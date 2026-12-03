from __future__ import annotations

import logging
import socket
import threading
import time
import uuid
from collections import deque
from typing import Any, Callable, Optional

from mgcs_sdk.constants import Command
from mgcs_sdk.exceptions import (
    MGCSAuthError,
    MGCSConnectionError,
    MGCSProtocolError,
    MGCSResponseError,
    MGCSTimeoutError,
)
from mgcs_sdk.tcp.protocol import FrameBuffer, PacketCodec

logger = logging.getLogger(__name__)

NotifyHandler = Callable[[dict[str, Any]], None]


class TcpTransport:
    """
    MGCS TCP 传输层：建连、鉴权 init、心跳、request/response 关联。

    组包/拆包/加解密由 ``libmgcs_proto.so`` 完成；本类只负责 TCP 与会话。
    """

    def __init__(
        self,
        host: str,
        port: int,
        *,
        encrypt_type: str = "aes_gcm",
        device_name: str = "mgcs_sdk",
        heartbeat_interval: float = 2.0,
        connect_timeout: float = 5.0,
    ):
        self.host = host
        self.port = port
        self.device_name = device_name
        self.heartbeat_interval = heartbeat_interval
        self.connect_timeout = connect_timeout
        # encrypt_type 保留兼容字段；实际加解密算法由 so 固定为 AES-GCM
        self.encrypt_type = encrypt_type

        self._codec = PacketCodec()
        self._sock: Optional[socket.socket] = None
        self._lock = threading.Lock()
        self._pending: dict[str, threading.Event] = {}
        self._responses: dict[str, dict[str, Any]] = {}
        self._notify_handlers: list[NotifyHandler] = []
        self._inbox: deque[dict[str, Any]] = deque(maxlen=200)
        self._running = False
        self._recv_thread: Optional[threading.Thread] = None
        self._hb_thread: Optional[threading.Thread] = None
        self._authenticated = False
        self._frame_buf = FrameBuffer()

    @property
    def connected(self) -> bool:
        return self._sock is not None and self._running

    @property
    def authenticated(self) -> bool:
        return self._authenticated

    def add_notify_handler(self, handler: NotifyHandler) -> None:
        self._notify_handlers.append(handler)

    def connect(self, *, auth_timeout: float = 3.0) -> dict[str, Any]:
        if self.connected:
            return {}
        sock = socket.create_connection((self.host, self.port), timeout=self.connect_timeout)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._sock = sock
        self._running = True
        self._authenticated = False
        self._recv_thread = threading.Thread(target=self._recv_loop, name="mgcs-sdk-recv", daemon=True)
        self._recv_thread.start()

        # 必须在 3s 内完成 init，否则中控会断连
        try:
            resp = self.request(
                Command.INIT,
                {"device_name": self.device_name},
                timeout=auth_timeout,
                require_auth=False,
            )
        except Exception as e:
            self.close()
            raise MGCSAuthError(f"init failed: {e}") from e

        code = resp.get("code", -1)
        if code != 0:
            self.close()
            raise MGCSAuthError(f"init rejected: code={code}, msg={resp.get('msg')}")
        self._authenticated = True

        if self.heartbeat_interval > 0:
            self._hb_thread = threading.Thread(target=self._heartbeat_loop, name="mgcs-sdk-hb", daemon=True)
            self._hb_thread.start()
        return resp

    def close(self) -> None:
        self._running = False
        self._authenticated = False
        sock = self._sock
        self._sock = None
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass
        for ev in list(self._pending.values()):
            ev.set()

    def request(
        self,
        command: str,
        data: Optional[dict[str, Any]] = None,
        *,
        timeout: float = 10.0,
        require_auth: bool = True,
        wait_response: bool = True,
    ) -> dict[str, Any]:
        if not self._sock or not self._running:
            raise MGCSConnectionError("connection lost; call connect() again")
        if require_auth and not self._authenticated:
            raise MGCSAuthError("not authenticated; call connect() first")

        request_id = "1" + uuid.uuid4().hex
        payload = {
            "command": command,
            "msg_type": "request",
            "request_id": request_id,
            "data": data or {},
        }
        packet = self._codec.build(
            payload,
            device_id=self.device_name[:12],
        )

        if wait_response:
            event = threading.Event()
            self._pending[request_id] = event
        else:
            event = None

        try:
            with self._lock:
                self._sock.sendall(packet)
            if not wait_response:
                return {"request_id": request_id, "sent": True}
            if not event.wait(timeout):
                self._pending.pop(request_id, None)
                raise MGCSTimeoutError(f"timeout waiting response for {command}")
            resp = self._responses.pop(request_id, None)
            self._pending.pop(request_id, None)
            if resp is None:
                raise MGCSTimeoutError(f"empty response for {command}")
            return resp
        except (BrokenPipeError, ConnectionResetError, OSError) as e:
            self.close()
            raise MGCSConnectionError(str(e)) from e

    def call(
        self,
        command: str,
        data: Optional[dict[str, Any]] = None,
        *,
        timeout: float = 10.0,
        raise_on_error: bool = True,
    ) -> dict[str, Any]:
        resp = self.request(command, data, timeout=timeout)
        if raise_on_error and resp.get("code", 0) not in (0, None):
            # 部分下行可能无 code；有 code 且非 0 视为失败
            if "code" in resp and resp["code"] != 0:
                raise MGCSResponseError(
                    resp.get("msg") or f"command failed: {command}",
                    code=int(resp["code"]),
                    response=resp,
                )
        return resp

    def _send_raw_payload(self, payload: dict[str, Any]) -> None:
        if not self._sock:
            raise MGCSConnectionError("socket not connected")
        packet = self._codec.build(
            payload,
            device_id=self.device_name[:12],
        )
        with self._lock:
            self._sock.sendall(packet)

    def _heartbeat_loop(self) -> None:
        while self._running and self._authenticated:
            try:
                payload = {
                    "command": Command.HEARTBEAT,
                    "msg_type": "request",
                    "request_id": "1" + uuid.uuid4().hex,
                    "data": {"device_name": self.device_name},
                }
                self._send_raw_payload(payload)
            except Exception as e:
                logger.debug("heartbeat send failed: %s", e)
                break
            time.sleep(self.heartbeat_interval)

    def _recv_loop(self) -> None:
        sock = self._sock
        if sock is None:
            return
        sock.settimeout(1.0)
        while self._running:
            try:
                chunk = sock.recv(65536)
                if not chunk:
                    logger.warning("peer closed connection")
                    break
                for frame in self._frame_buf.feed(chunk):
                    self._handle_frame(frame)
            except socket.timeout:
                continue
            except OSError:
                break
            except Exception as e:
                logger.exception("recv loop error: %s", e)
                break
        self.close()

    def _handle_frame(self, frame: bytes) -> None:
        try:
            payload = self._codec.parse(frame)
        except MGCSProtocolError as e:
            logger.warning("drop bad frame: %s", e)
            return
        request_id = payload.get("request_id")
        if request_id and request_id in self._pending:
            self._responses[request_id] = payload
            self._pending[request_id].set()
            return
        self._inbox.append(payload)
        for handler in list(self._notify_handlers):
            try:
                handler(payload)
            except Exception:
                logger.exception("notify handler error")
