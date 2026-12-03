from __future__ import annotations

from typing import Any

from mgcs_sdk.exceptions import MGCSProtocolError
from mgcs_sdk.tcp._native import NativeCodec, NativeFrameBuffer


class PacketCodec:
    """MGCS TCP 编解码入口"""

    def __init__(self) -> None:
        self._native = NativeCodec()

    def build(
        self,
        payload: dict[str, Any],
        *,
        message_type: int = 0,
        device_id: str = "sdk",
        **_ignored: Any,
    ) -> bytes:
        return self._native.pack(payload, device_id=device_id, message_type=int(message_type))

    def validate(self, packet: bytes) -> bool:
        return self._native.validate(packet)

    def parse(self, packet: bytes) -> dict[str, Any]:
        """解密并返回业务 JSON payload"""
        try:
            return self._native.unpack(packet)
        except MGCSProtocolError:
            raise
        except Exception as e:
            raise MGCSProtocolError(f"decrypt/parse failed: {e}") from e


class FrameBuffer:
    """字节流切帧入口"""

    def __init__(self) -> None:
        self._native = NativeFrameBuffer()

    def feed(self, data: bytes) -> list[bytes]:
        return self._native.feed(data)
