"""MGCS 中控第三方 Python SDK。

推荐用法（进程内单连接）::

    from mgcs_sdk import get_client, shutdown_client, MGCSClientConfig

    client = get_client(MGCSClientConfig(host="..."))
    client.remote_control(forward=0.2)
    shutdown_client()

查询支持的方法与传参::

    import mgcs_sdk
    mgcs_sdk.list_apis()
    mgcs_sdk.help_api("remote_control")
"""

from mgcs_sdk.api_help import get_api_names, help_api, list_apis
from mgcs_sdk.client import MGCSClient, MGCSClientConfig, get_client, shutdown_client
from mgcs_sdk.constants import Command, HandSide
from mgcs_sdk.exceptions import (
    MGCSAuthError,
    MGCSClientConflictError,
    MGCSConnectionError,
    MGCSError,
    MGCSProtocolError,
    MGCSResponseError,
    MGCSTimeoutError,
)

__all__ = [
    "MGCSClient",
    "MGCSClientConfig",
    "get_client",
    "shutdown_client",
    "list_apis",
    "help_api",
    "get_api_names",
    "HandSide",
    "Command",
    "MGCSError",
    "MGCSConnectionError",
    "MGCSAuthError",
    "MGCSProtocolError",
    "MGCSResponseError",
    "MGCSTimeoutError",
    "MGCSClientConflictError",
]

__version__ = "0.1.0"
