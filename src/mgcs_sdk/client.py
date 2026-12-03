from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from types import TracebackType
from typing import Any, Callable, ClassVar, Mapping, Optional, Sequence, Type

try:
    from typing import Self
except ImportError:  # Python < 3.11
    from typing_extensions import Self  # type: ignore

from mgcs_sdk.constants import Command, HandSide
from mgcs_sdk.exceptions import MGCSClientConflictError
from mgcs_sdk.tcp.connection import TcpTransport

logger = logging.getLogger(__name__)
NotifyHandler = Callable[[dict[str, Any]], None]


@dataclass
class MGCSClientConfig:
    """连接中控的配置。

    通信密钥与客户端身份由 SDK 内置，二开用户无需也不应配置。
    二次开发权限由中控侧 license 校验。

    Attributes:
        host: 中控 IP。
        port: TCP 端口，默认 ``8007``。
        encrypt_type: 加密方式，默认 ``aes_gcm``（一般无需改）。
        device_name: 鉴权用设备名。
        heartbeat_interval: 心跳间隔秒；``0`` 关闭。
        connect_timeout: TCP 建连超时秒。
        default_timeout: ``call()`` 默认等待应答超时秒。
    """

    host: str = "127.0.0.1"
    port: int = 8007
    encrypt_type: str = "aes_gcm"
    device_name: str = "mgcs_sdk"
    heartbeat_interval: float = 2.0
    connect_timeout: float = 5.0
    default_timeout: float = 10.0

    def identity(self) -> tuple:
        """用于判断是否同一条中控连接目标。"""
        return (
            self.host,
            self.port,
            self.encrypt_type,
            self.device_name,
        )


class MGCSClient:
    """MGCS 中控 TCP 客户端。

    **推荐**：进程内用 ``get_client(cfg)`` 取共享实例，避免反复建连::

        client = get_client(MGCSClientConfig(host="..."))
        client.remote_control(forward=0.2)
        # 进程退出前：shutdown_client()

    仅短脚本可用 ``with MGCSClient(cfg) as client:``（退出时会断连）。

    IDE 输入 ``client.`` 时可补全的主要方法：

    - 连接: ``connect`` / ``close`` / ``on_notify``
    - 遥控: ``remote_control`` / ``stop_motion_velocity``
    - 灵巧手: ``hand_open`` / ``hand_close`` / ``hand_set_fingers``
    - 安全: ``soft_stop``
    - 状态: ``get_network_state`` / ``get_bms_state``
    - 动作库: ``get_action_libraries`` / ``start_action``
    - SLAM: ``start_mapping`` / ``finish_mapping`` / ``start_localization``
    - 轮式导航: ``start_record_path`` / ``end_record_path`` / ``list_record_paths`` /
      ``delete_record_path`` / ``follow_path`` / ``go_to_pose`` / ``turning``
    - 语音: ``play_tts``
    - 扩展: ``call`` （任意中控 command）
    """

    config: MGCSClientConfig
    _shared: ClassVar[Optional[MGCSClient]] = None
    _shared_lock: ClassVar[threading.RLock] = threading.RLock()

    def __init__(self, config: MGCSClientConfig, *, _shared: bool = False) -> None:
        self.config = config
        self._is_shared = _shared
        self._transport = TcpTransport(
            config.host,
            config.port,
            encrypt_type=config.encrypt_type,
            device_name=config.device_name,
            heartbeat_interval=config.heartbeat_interval,
            connect_timeout=config.connect_timeout,
        )
        if not _shared and MGCSClient._shared is not None:
            logger.warning(
                "新建了独立 MGCSClient，但进程内已有 get_client() 共享实例；"
                "业务代码请优先使用 get_client()，避免多条 TCP 连接。"
            )

    @classmethod
    def shared(
        cls,
        config: Optional[MGCSClientConfig] = None,
        *,
        connect: bool = True,
        replace: bool = False,
    ) -> MGCSClient:
        """获取进程内唯一共享客户端（线程安全）。

        Args:
            config: 首次创建必填；之后可省略，直接返回已有实例。
            connect: 是否自动 ``connect()``（已连接则跳过）。
            replace: 若已有共享实例且配置不同，``True`` 则关闭旧连接再建；
                ``False``（默认）则抛 ``MGCSClientConflictError``。
        """
        with cls._shared_lock:
            existing = cls._shared
            if existing is not None:
                if config is not None and config.identity() != existing.config.identity():
                    if not replace:
                        raise MGCSClientConflictError(
                            "shared MGCSClient already exists with different config; "
                            "reuse get_client() without new config, or shutdown_client() first, "
                            "or pass replace=True"
                        )
                    existing.close()
                    cls._shared = None
                    existing = None
                else:
                    if connect:
                        existing.connect()
                    return existing

            if config is None:
                raise ValueError("config is required when creating the shared MGCSClient")
            client = cls(config, _shared=True)
            if connect:
                try:
                    client.connect()
                except Exception:
                    client.close()
                    raise
            cls._shared = client
            return client

    @classmethod
    def get_shared(cls) -> Optional[MGCSClient]:
        """返回当前共享实例（可能为 ``None``），不创建、不断开。"""
        return cls._shared

    @classmethod
    def shutdown_shared(cls) -> None:
        """关闭并清空进程内共享客户端。"""
        with cls._shared_lock:
            if cls._shared is not None:
                cls._shared.close()
                cls._shared = None

    @property
    def connected(self) -> bool:
        return self._transport.connected and self._transport.authenticated

    @property
    def transport(self) -> TcpTransport:
        """底层 TCP 传输（一般业务代码无需直接使用）。"""
        return self._transport

    def connect(self) -> dict[str, Any]:
        """连接中控并完成 ``/mgcs/net/init`` 鉴权。

        已连接且已鉴权时直接返回空 dict，不会重复建连。
        """
        if self._transport.connected and self._transport.authenticated:
            return {}
        return self._transport.connect()

    def close(self) -> None:
        """断开 TCP 并停止心跳。

        若关闭的是共享实例，会同步清空 ``get_client()`` 缓存。
        """
        self._transport.close()
        with MGCSClient._shared_lock:
            if MGCSClient._shared is self:
                MGCSClient._shared = None

    def __enter__(self) -> Self:
        self.connect()
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        # 共享实例不在 with 退出时断连，避免业务模块互相踢连接
        if self._is_shared:
            return
        self.close()

    def on_notify(self, handler: NotifyHandler) -> None:
        """订阅中控主动下发 / 未匹配 request_id 的消息。"""
        self._transport.add_notify_handler(handler)

    @staticmethod
    def list_apis(*, lang: str = "zh", category: Optional[str] = None, as_text: bool = True):
        """列出支持的方法（中英文）。详见 ``mgcs_sdk.list_apis``。"""
        from mgcs_sdk.api_help import list_apis as _list_apis

        return _list_apis(lang=lang, category=category, as_text=as_text)

    @staticmethod
    def help_api(name: str, *, lang: str = "zh", as_text: bool = True):
        """查询某方法传参。详见 ``mgcs_sdk.help_api``。"""
        from mgcs_sdk.api_help import help_api as _help_api

        return _help_api(name, lang=lang, as_text=as_text)

    # ---- 通用调用 ----

    def call(
        self,
        command: str,
        data: Optional[dict[str, Any]] = None,
        *,
        timeout: Optional[float] = None,
        wait_response: bool = True,
        raise_on_error: bool = True,
    ) -> dict[str, Any]:
        """按中控 command 路径透传调用（二开扩展入口）。

        Args:
            command: 如 ``/mgcs/bms/bms_state``。
            data: 请求体 ``data`` 字段。
            timeout: 等待应答超时；默认用 ``config.default_timeout``。
            wait_response: 是否等待应答（遥控类可 ``False``）。
            raise_on_error: 应答 ``code != 0`` 时是否抛 ``MGCSResponseError``。
        """
        to = self.config.default_timeout if timeout is None else timeout
        if wait_response:
            return self._transport.call(command, data, timeout=to, raise_on_error=raise_on_error)
        return self._transport.request(command, data, timeout=to, wait_response=False)

    # ---- 遥控 / 安全 ----

    def remote_control(
        self,
        forward: float = 0.0,
        lateral: float = 0.0,
        angular: float = 0.0,
    ) -> dict[str, Any]:
        """发送遥控速度（``/mgcs/remote_control``）。

        线速度与角速度可同时下发。中控成功路径通常不回包，本方法默认不等待应答。

        Args:
            forward: 前进线速度 m/s，前进为正、后退为负。
            lateral: 横移线速度 m/s，左正右负。
            angular: 偏航角速度 rad/s，左转为正、右转为负。

        Examples:
            >>> client.remote_control(forward=0.2)
            >>> client.remote_control(forward=0.2, angular=0.15)  # 边走边转
            >>> client.remote_control(lateral=-0.1)               # 右移
        """
        return self.call(
            Command.REMOTE_CONTROL,
            {
                "forward_velocity": float(forward),
                "lateral_velocity": float(lateral),
                "angular_velocity": float(angular),
            },
            wait_response=False,
        )

    def stop_motion_velocity(self) -> dict[str, Any]:
        """遥控速度清零（非软急停）。等价于 ``remote_control(0, 0, 0)``。"""
        return self.remote_control(0.0, 0.0, 0.0)

    # ---- 灵巧手（对应 hand_control_base open/close）----

    @staticmethod
    def _normalize_which_hand(which_hand: int | HandSide | str) -> int:
        if isinstance(which_hand, HandSide):
            return int(which_hand)
        if isinstance(which_hand, str):
            key = which_hand.strip().lower()
            if key in ("right", "r", "右手"):
                return int(HandSide.RIGHT)
            if key in ("left", "l", "左手"):
                return int(HandSide.LEFT)
            raise ValueError("which_hand must be HandSide, 0/1, or 'left'/'right'")
        return int(which_hand)

    def hand_open(self, which_hand: int | HandSide | str = HandSide.RIGHT) -> dict[str, Any]:
        """张开灵巧手（``/mgcs/hand_control/open``）。

        Args:
            which_hand: 手侧。``1`` / ``HandSide.RIGHT`` / ``"right"`` 为右手；
                ``0`` / ``HandSide.LEFT`` / ``"left"`` 为左手。默认右手。

        Examples:
            >>> client.hand_open()
            >>> client.hand_open(HandSide.LEFT)
            >>> client.hand_open("right")
        """
        return self.call(
            Command.HAND_OPEN,
            {"which_hand": self._normalize_which_hand(which_hand)},
        )

    def hand_close(self, which_hand: int | HandSide | str = HandSide.RIGHT) -> dict[str, Any]:
        """闭合灵巧手（``/mgcs/hand_control/close``）。

        Args:
            which_hand: 手侧。``1`` / ``HandSide.RIGHT`` / ``"right"`` 为右手；
                ``0`` / ``HandSide.LEFT`` / ``"left"`` 为左手。默认右手。

        Examples:
            >>> client.hand_close()
            >>> client.hand_close(HandSide.LEFT)
        """
        return self.call(
            Command.HAND_CLOSE,
            {"which_hand": self._normalize_which_hand(which_hand)},
        )

    def hand_set_fingers(
        self,
        which_hand: int | HandSide | str = HandSide.RIGHT,
        positions: Optional[Sequence[int]] = None,
        torques: Optional[Sequence[int]] = None,
        *,
        torque: int = 500,
        thumb_pos_0: Optional[int] = None,
        thumb_pos_1: Optional[int] = None,
        index_pos: Optional[int] = None,
        middle_pos: Optional[int] = None,
        ring_pos: Optional[int] = None,
        pinky_pos: Optional[int] = None,
    ) -> dict[str, Any]:
        """自定义控制各手指位置/力矩（``/mgcs/hand_control/set_fingers``）。

        手指顺序（``positions`` / ``torques`` 长度均为 6）::

            [thumb_pos_0, thumb_pos_1, index_pos, middle_pos, ring_pos, pinky_pos]

        行程通常 ``0~2000``。可传 ``positions`` 列表，或分别传各指命名参数。

        Args:
            which_hand: 手侧，同 ``hand_open``。
            positions: 6 个位置值；与命名参数二选一（命名参数优先补齐到列表）。
            torques: 6 个力矩；缺省则六指统一为 ``torque``。
            torque: 统一力矩默认 500。
            thumb_pos_0 / thumb_pos_1 / index_pos / middle_pos / ring_pos / pinky_pos:
                单指位置（不传 ``positions`` 时使用，未给的指默认 0）。

        Examples:
            >>> client.hand_set_fingers(positions=[0, 0, 1000, 1000, 1000, 1000])
            >>> client.hand_set_fingers(
            ...     which_hand="left",
            ...     thumb_pos_0=0, thumb_pos_1=500,
            ...     index_pos=1500, middle_pos=1500, ring_pos=1500, pinky_pos=1500,
            ...     torque=500,
            ... )
        """
        named = [thumb_pos_0, thumb_pos_1, index_pos, middle_pos, ring_pos, pinky_pos]
        if any(v is not None for v in named):
            pos_list = [0 if v is None else int(v) for v in named]
        elif positions is not None:
            pos_list = [int(x) for x in positions]
        else:
            raise ValueError("provide positions=[...] or named finger fields")

        if len(pos_list) != 6:
            raise ValueError("positions must have 6 values")

        payload: dict[str, Any] = {
            "which_hand": self._normalize_which_hand(which_hand),
            "positions": pos_list,
            "torque": int(torque),
        }
        if torques is not None:
            tq = [int(x) for x in torques]
            if len(tq) != 6:
                raise ValueError("torques must have 6 values")
            payload["torques"] = tq
        return self.call(Command.HAND_SET_FINGERS, payload)

    def soft_stop(self, active: bool = True) -> dict[str, Any]:
        """软急停。

        Args:
            active: ``True`` 触发急停，``False`` 解除。
        """
        return self.call(Command.SOFT_STOP, {"status": 1 if active else 0})

    # ---- 状态 ----

    def get_network_state(self) -> dict[str, Any]:
        """查询网络/客户端连接状态。"""
        return self.call(Command.NETWORK_STATE, {})

    def get_bms_state(self) -> dict[str, Any]:
        """查询电池 BMS 状态。

        成功时 ``data`` 主要字段：``charge``（0~100）、``power_bat_soc``、
        ``charge_status``（0 空闲 / 1 启动 / 2 充电中 / 3 停止 / 4 故障）、
        ``realtime_voltage_mv``、``realtime_current_ma`` 等。
        """
        return self.call(Command.BMS_STATE, {})

    # ---- 动作库 ----

    def get_action_libraries(self, language: str = "zho") -> dict[str, Any]:
        """查询动作库列表（``/mgcs/get_action_libraries``）。

        Args:
            language: 显示语言。``zho`` 中文，``eng`` 英文；其它值中控会回退为 ``eng``。

        Returns:
            中控应答；成功时 ``data.action`` 为动作列表，每项含
            ``command`` / ``action_name`` / ``action_type`` / ``name`` / ``exec_time``。

        Examples:
            >>> resp = client.get_action_libraries()
            >>> for item in resp.get("data", {}).get("action", []):
            ...     print(item["action_name"], item["name"])
        """
        lang = (language or "zho").strip().lower()
        if lang in ("zh", "cn", "chinese", "zho"):
            lang = "zho"
        elif lang in ("en", "eng", "english"):
            lang = "eng"
        return self.call(Command.GET_ACTION_LIBRARIES, {"language": lang})

    def start_action(self, action_name: str, command: Optional[str] = None) -> dict[str, Any]:
        """调用/执行动作库中的动作（``/mgcs/action_lib/start_action``）。

        Args:
            action_name: 动作名，来自 ``get_action_libraries()`` 返回的 ``action_name``。
            command: 可选，透传给中控的动作 command；一般可不传。

        Examples:
            >>> client.start_action("hello1")
        """
        if not action_name:
            raise ValueError("action_name is required")
        payload: dict[str, Any] = {"action_name": str(action_name)}
        if command is not None:
            payload["command"] = command
        return self.call(Command.START_ACTION, payload)

    # ---- SLAM ----

    def start_mapping(self, map_name: str) -> dict[str, Any]:
        """开始建图。

        Args:
            map_name: 地图名称。

        Returns:
            中控应答 dict。成功时 ``code==0``，``data`` 通常为空。
        """
        if not map_name:
            raise ValueError("map_name is required")
        return self.call(Command.SLAM_START_MAPPING, {"map_name": str(map_name)})

    def finish_mapping(self) -> dict[str, Any]:
        """结束建图并保存地图。

        Returns:
            中控应答 dict。成功时 ``code==0``，``data`` 为地图保存信息（中控透传）。
        """
        return self.call(Command.SLAM_FINISH_MAPPING, {})

    def start_localization(self, map_name: Optional[str] = None) -> dict[str, Any]:
        """开始定位（切换到定位模式）。

        Args:
            map_name: 地图名称；缺省时由中控使用当前激活地图。

        Returns:
            中控应答 dict。成功时 ``data`` 含 ``map_name``。
        """
        payload: dict[str, Any] = {}
        if map_name:
            payload["map_name"] = str(map_name)
        return self.call(Command.SLAM_START_LOCALIZATION, payload)

    # ---- 轮式导航 ----

    def start_record_path(self, scene_name: str, file_name: str) -> dict[str, Any]:
        """开始录制轨迹。

        Args:
            scene_name: 场景名。
            file_name: 轨迹文件名（不含扩展名）。

        Returns:
            中控应答 dict。成功时 ``data`` 含 ``scene_name`` / ``file_name``。
        """
        if not scene_name or not file_name:
            raise ValueError("scene_name and file_name are required")
        return self.call(
            Command.PATH_RECORD_START,
            {"scene_name": str(scene_name), "file_name": str(file_name)},
        )

    def end_record_path(self) -> dict[str, Any]:
        """结束录制轨迹。

        Returns:
            中控应答 dict。成功时 ``data`` 通常为空。
        """
        return self.call(Command.PATH_RECORD_END, {})

    def list_record_paths(self) -> dict[str, Any]:
        """查询已录制轨迹列表。

        Returns:
            中控应答 dict。成功时 ``data`` 含 ``base_dir`` 与 ``scenes`` 列表。
        """
        return self.call(Command.PATH_RECORD_LIST, {})

    def delete_record_path(self, scene_name: str, file_name: str) -> dict[str, Any]:
        """删除已录制轨迹。

        Args:
            scene_name: 场景名。
            file_name: 轨迹文件名（不含扩展名）。

        Returns:
            中控应答 dict。成功时 ``data`` 含 ``scene_name`` / ``file_name``。
        """
        if not scene_name or not file_name:
            raise ValueError("scene_name and file_name are required")
        return self.call(
            Command.PATH_RECORD_DELETE,
            {"scene_name": str(scene_name), "file_name": str(file_name)},
        )

    def follow_path(
        self,
        task_path: str,
        execute_code: Any = 0,
        *,
        timeout: Optional[float] = 600.0,
    ) -> dict[str, Any]:
        """轮式循迹（中控侧阻塞至循迹结束，等待时间可能较长）。

        Args:
            task_path: 轨迹路径（中控约定字段）。
            execute_code: 执行码（中控约定字段）。
            timeout: 等待中控应答超时秒；默认 600。传 ``None`` 则用 ``config.default_timeout``。

        Returns:
            中控应答 dict。成功时 ``data`` 含 ``success`` / ``code``。
        """
        if not task_path:
            raise ValueError("task_path is required")
        return self.call(
            Command.NAV_FOLLOW_PATH,
            {"task_path": str(task_path), "execute_code": execute_code},
            timeout=timeout,
        )

    def go_to_pose(
        self,
        x: float,
        y: float,
        map_name: str,
        *,
        z: float = 0.0,
        yaw: float = 0.0,
        frame_id: str = "map",
        timeout: int = 120,
    ) -> dict[str, Any]:
        """定点导航（自主规划到地图坐标；中控侧阻塞至到达或失败）。

        Args:
            x: 目标 X。
            y: 目标 Y。
            map_name: 地图名称。
            z: 目标 Z，默认 0。
            yaw: 航向角（弧度），默认 0。
            frame_id: 坐标系，默认 ``map``。
            timeout: 导航超时秒，同时作为 SDK 等待应答超时（再加 5 秒缓冲），默认 120。

        Returns:
            中控应答 dict。成功时 ``data`` 含底层结果（如 ``success``）。
        """
        if not map_name:
            raise ValueError("map_name is required")
        wait = float(timeout) + 5.0
        return self.call(
            Command.NAV_GO_TO_POSE,
            {
                "x": float(x),
                "y": float(y),
                "z": float(z),
                "yaw": float(yaw),
                "map_name": str(map_name),
                "frame_id": str(frame_id),
                "timeout": int(timeout),
            },
            timeout=wait,
        )

    def turning(self, code: Any) -> dict[str, Any]:
        """原地旋转。

        Args:
            code: 转向代码（0 不动，1 左转 90，2 右转 90，3 右转 180）。

        Returns:
            中控应答 dict。成功时 ``data`` 含 ``turning_code``。
        """
        return self.call(Command.NAV_TURNING, {"code": code})

    # ---- TTS ----

    def play_tts(self, text: str, **extra: Any) -> dict[str, Any]:
        """播放 TTS。

        Args:
            text: 播报文本。
            **extra: 其它中控字段透传。
        """
        payload: dict[str, Any] = {"text": text}
        payload.update(extra)
        return self.call(Command.PLAY_TTS, payload)


def get_client(
    config: Optional[MGCSClientConfig] = None,
    *,
    connect: bool = True,
    replace: bool = False,
) -> MGCSClient:
    """获取进程内唯一共享 ``MGCSClient``（推荐入口）。

    多次调用返回同一实例，不会重复创建 TCP 连接::

        client = get_client(MGCSClientConfig(host="..."))
        # 其它模块再次：
        client = get_client()  # 直接复用

    进程退出前调用 ``shutdown_client()``。
    """
    return MGCSClient.shared(config, connect=connect, replace=replace)


def shutdown_client() -> None:
    """关闭共享客户端，释放 TCP 连接。"""
    MGCSClient.shutdown_shared()
