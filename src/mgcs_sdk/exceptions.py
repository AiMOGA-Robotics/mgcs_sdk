from __future__ import annotations

from typing import Any, Optional


class MGCSError(Exception):
    """SDK 基类异常。"""


class MGCSConnectionError(MGCSError):
    """TCP 连接失败或已断开。"""


class MGCSAuthError(MGCSError):
    """鉴权 / init 失败。"""


class MGCSProtocolError(MGCSError):
    """帧校验、解密或协议解析失败。"""


class MGCSTimeoutError(MGCSError):
    """等待中控应答超时。"""


class MGCSResponseError(MGCSError):
    """中控返回业务错误（code != 0）。"""

    def __init__(self, message: str, *, code: int = -1, response: Optional[dict[str, Any]] = None):
        super().__init__(message)
        self.code = code
        self.response = response or {}


class MGCSClientConflictError(MGCSError):
    """进程内已有共享 Client，又用不同配置去 get_client。"""
