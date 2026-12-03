"""内置 API 查询：列出方法、查看传参（中英文）。

用法::

    import mgcs_sdk
    mgcs_sdk.list_apis()                 # 打印全部方法
    mgcs_sdk.help_api("remote_control")  # 打印某方法传参

    # 或拿结构化数据
    mgcs_sdk.list_apis(as_text=False)
    mgcs_sdk.help_api("remote_control", as_text=False)
"""

from __future__ import annotations

from typing import Any, Optional

# 公开业务 API 目录（与 MGCSClient 方法对齐；不含 connect/close 等生命周期）
API_CATALOG: dict[str, dict[str, Any]] = {
    "call": {
        "category": "general",
        "zh": "按中控 command 路径透传调用（二开扩展入口）",
        "en": "Call any MGCS command path (extension entry)",
        "command": None,
        "example": 'client.call("/mgcs/bms/bms_state", {})',
        "params": [
            {
                "name": "command",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "中控命令路径，如 /mgcs/bms/bms_state",
                "en": "MGCS command path, e.g. /mgcs/bms/bms_state",
            },
            {
                "name": "data",
                "type": "dict | None",
                "default": None,
                "required": False,
                "zh": "请求体 data 字段",
                "en": "Request body data field",
            },
            {
                "name": "timeout",
                "type": "float | None",
                "default": None,
                "required": False,
                "keyword_only": True,
                "zh": "等待应答超时秒；默认用 config.default_timeout",
                "en": "Response timeout in seconds; default config.default_timeout",
            },
            {
                "name": "wait_response",
                "type": "bool",
                "default": True,
                "required": False,
                "keyword_only": True,
                "zh": "是否等待应答",
                "en": "Whether to wait for response",
            },
            {
                "name": "raise_on_error",
                "type": "bool",
                "default": True,
                "required": False,
                "keyword_only": True,
                "zh": "应答 code!=0 时是否抛异常",
                "en": "Raise if response code != 0",
            },
        ],
    },
    "remote_control": {
        "category": "motion",
        "zh": "发送遥控速度；线速度与角速度可同时下发",
        "en": "Send teleop velocity; linear and angular may be set together",
        "command": "/mgcs/remote_control",
        "example": "client.remote_control(forward=0.2, angular=0.15)",
        "params": [
            {
                "name": "forward",
                "type": "float",
                "default": 0.0,
                "required": False,
                "zh": "前后线速度 m/s；前进为正、后退为负",
                "en": "Longitudinal speed m/s; forward +, backward -",
            },
            {
                "name": "lateral",
                "type": "float",
                "default": 0.0,
                "required": False,
                "zh": "左右横移 m/s；左正右负",
                "en": "Lateral speed m/s; left +, right -",
            },
            {
                "name": "angular",
                "type": "float",
                "default": 0.0,
                "required": False,
                "zh": "偏航角速度 rad/s；左转正、右转负",
                "en": "Yaw rate rad/s; CCW +, CW -",
            },
        ],
    },
        "stop_motion_velocity": {
        "category": "motion",
        "zh": "遥控速度清零（非软急停）",
        "en": "Zero teleop velocity (not soft-stop)",
        "command": "/mgcs/remote_control",
        "example": "client.stop_motion_velocity()",
        "params": [],
    },
    "hand_open": {
        "category": "hand",
        "zh": "张开灵巧手（对应中控 /mgcs/hand_control/open）",
        "en": "Open dexterous hand (/mgcs/hand_control/open)",
        "command": "/mgcs/hand_control/open",
        "example": 'client.hand_open("right")  # or HandSide.RIGHT / 1',
        "params": [
            {
                "name": "which_hand",
                "type": "int | HandSide | str",
                "default": 1,
                "required": False,
                "zh": "手侧：1/RIGHT/\"right\"=右手；0/LEFT/\"left\"=左手。默认右手",
                "en": "Hand side: 1/RIGHT/\"right\"=right; 0/LEFT/\"left\"=left. Default right",
            },
        ],
    },
        "hand_close": {
        "category": "hand",
        "zh": "闭合灵巧手（对应中控 /mgcs/hand_control/close）",
        "en": "Close dexterous hand (/mgcs/hand_control/close)",
        "command": "/mgcs/hand_control/close",
        "example": 'client.hand_close(HandSide.LEFT)',
        "params": [
            {
                "name": "which_hand",
                "type": "int | HandSide | str",
                "default": 1,
                "required": False,
                "zh": "手侧：1/RIGHT/\"right\"=右手；0/LEFT/\"left\"=左手。默认右手",
                "en": "Hand side: 1/RIGHT/\"right\"=right; 0/LEFT/\"left\"=left. Default right",
            },
        ],
    },
    "hand_set_fingers": {
        "category": "hand",
        "zh": "自定义各手指位置/力矩（行程约 0~2000）",
        "en": "Set each finger position/torque (range ~0..2000)",
        "command": "/mgcs/hand_control/set_fingers",
        "example": "client.hand_set_fingers(positions=[0,0,1000,1000,1000,1000], torque=500)",
        "params": [
            {
                "name": "which_hand",
                "type": "int | HandSide | str",
                "default": 1,
                "required": False,
                "zh": "手侧：1/RIGHT/\"right\"=右手；0/LEFT/\"left\"=左手",
                "en": "Hand side: 1/RIGHT/right or 0/LEFT/left",
            },
            {
                "name": "positions",
                "type": "Sequence[int] | None",
                "default": None,
                "required": False,
                "zh": "6 值列表 [拇指0, 拇指1, 食指, 中指, 无名指, 小指]；也可改用命名参数",
                "en": "6 values [thumb0, thumb1, index, middle, ring, pinky]; or use named args",
            },
            {
                "name": "torques",
                "type": "Sequence[int] | None",
                "default": None,
                "required": False,
                "zh": "6 个力矩；不传则六指统一用 torque",
                "en": "6 torques; if omitted, all use torque",
            },
            {
                "name": "torque",
                "type": "int",
                "default": 500,
                "required": False,
                "keyword_only": True,
                "zh": "统一力矩（torques 未给时）",
                "en": "Uniform torque when torques omitted",
            },
            {
                "name": "thumb_pos_0 / thumb_pos_1 / index_pos / middle_pos / ring_pos / pinky_pos",
                "type": "int | None",
                "default": None,
                "required": False,
                "keyword_only": True,
                "zh": "单指位置命名参数（不传 positions 时使用，未给默认 0）",
                "en": "Per-finger named positions when positions omitted",
            },
        ],
    },
    "soft_stop": {
        "category": "safety",
        "zh": "软急停：触发或解除",
        "en": "Soft emergency stop: engage or release",
        "command": "/mgcs/action/soft_stop",
        "example": "client.soft_stop(True)",
        "params": [
            {
                "name": "active",
                "type": "bool",
                "default": True,
                "required": False,
                "zh": "True 触发急停，False 解除",
                "en": "True engage, False release",
            },
        ],
    },
    "get_network_state": {
        "category": "status",
        "zh": "查询网络/客户端连接状态",
        "en": "Query network / client connection state",
        "command": "mgcs_network_state",
        "example": "client.get_network_state()",
        "params": [],
    },
    "get_bms_state": {
        "category": "status",
        "zh": "查询电池 BMS 状态；data 含 charge(0~100)、power_bat_soc、charge_status(0空闲/1启动/2充电中/3停止/4故障)、realtime_voltage_mv、realtime_current_ma 等",
        "en": "Query BMS state; data includes charge(0~100), power_bat_soc, charge_status(0 idle/1 start/2 charging/3 stop/4 fault), voltage/current, etc.",
        "command": "/mgcs/bms/bms_state",
        "example": "client.get_bms_state()",
        "params": [],
    },
    "get_action_libraries": {
        "category": "action",
        "zh": "查询动作库列表",
        "en": "List action library entries",
        "command": "/mgcs/get_action_libraries",
        "example": 'client.get_action_libraries(language="zho")',
        "params": [
            {
                "name": "language",
                "type": "str",
                "default": "zho",
                "required": False,
                "zh": "显示语言：zho=中文，eng=英文",
                "en": "Display language: zho or eng",
            },
        ],
    },
    "start_action": {
        "category": "action",
        "zh": "执行动作库中的指定动作",
        "en": "Start/execute an action from the action library",
        "command": "/mgcs/action_lib/start_action",
        "example": 'client.start_action("hello1")',
        "params": [
            {
                "name": "action_name",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "动作名，来自 get_action_libraries() 的 action_name",
                "en": "Action name from get_action_libraries()",
            },
            {
                "name": "command",
                "type": "str | None",
                "default": None,
                "required": False,
                "zh": "可选，透传中控动作 command，一般可不传",
                "en": "Optional MGCS action command pass-through",
            },
        ],
    },
    "start_mapping": {
        "category": "slam",
        "zh": "开始建图；成功时 data 通常为空",
        "en": "Start SLAM mapping; data usually empty on success",
        "command": "/mgcs/slam/start_mapping",
        "example": 'client.start_mapping("office_floor1")',
        "params": [
            {
                "name": "map_name",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "地图名称",
                "en": "Map name",
            },
        ],
    },
    "finish_mapping": {
        "category": "slam",
        "zh": "结束建图并保存地图；data 为地图保存信息",
        "en": "Finish SLAM mapping; data is saved map info",
        "command": "/mgcs/slam/finish_mapping",
        "example": "client.finish_mapping()",
        "params": [],
    },
    "start_localization": {
        "category": "slam",
        "zh": "开始定位；成功时 data 含 map_name",
        "en": "Start localization; data has map_name on success",
        "command": "/mgcs/slam/set_localization_mode",
        "example": 'client.start_localization("office_floor1")',
        "params": [
            {
                "name": "map_name",
                "type": "str | None",
                "default": None,
                "required": False,
                "zh": "地图名称；缺省时由中控使用当前激活地图",
                "en": "Map name; defaults to activated map on MGCS",
            },
        ],
    },
    "start_record_path": {
        "category": "nav",
        "zh": "开始录制轨迹；data 含 scene_name/file_name",
        "en": "Start path recording; data has scene_name/file_name",
        "command": "/mgcs/wheels_nav/path_record_start",
        "example": 'client.start_record_path("scene_a", "path1")',
        "params": [
            {
                "name": "scene_name",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "场景名",
                "en": "Scene name",
            },
            {
                "name": "file_name",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "轨迹文件名（不含扩展名）",
                "en": "Trajectory file name (no extension)",
            },
        ],
    },
    "end_record_path": {
        "category": "nav",
        "zh": "结束录制轨迹",
        "en": "End path trajectory recording",
        "command": "/mgcs/wheels_nav/path_record_end",
        "example": "client.end_record_path()",
        "params": [],
    },
    "list_record_paths": {
        "category": "nav",
        "zh": "查询轨迹列表；data 含 base_dir/scenes",
        "en": "List trajectories; data has base_dir/scenes",
        "command": "/mgcs/wheels_nav/path_record_list",
        "example": "client.list_record_paths()",
        "params": [],
    },
    "delete_record_path": {
        "category": "nav",
        "zh": "删除轨迹；data 含 scene_name/file_name",
        "en": "Delete trajectory; data has scene_name/file_name",
        "command": "/mgcs/wheels_nav/path_record_delete",
        "example": 'client.delete_record_path("scene_a", "path1")',
        "params": [
            {
                "name": "scene_name",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "场景名",
                "en": "Scene name",
            },
            {
                "name": "file_name",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "轨迹文件名（不含扩展名）",
                "en": "Trajectory file name (no extension)",
            },
        ],
    },
    "follow_path": {
        "category": "nav",
        "zh": "轮式循迹；返回 data 含 success/code",
        "en": "Wheeled follow path; data has success/code",
        "command": "/mgcs/wheels_nav/go_follow_path",
        "example": 'client.follow_path("/home/data/moga_record_path/scene_a/path1.json", 0)',
        "params": [
            {
                "name": "task_path",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "轨迹路径（中控约定字段）",
                "en": "Trajectory path (MGCS field)",
            },
            {
                "name": "execute_code",
                "type": "Any",
                "default": 0,
                "required": False,
                "zh": "执行码（中控约定字段）",
                "en": "Execute code (MGCS field)",
            },
            {
                "name": "timeout",
                "type": "float | None",
                "default": 600.0,
                "required": False,
                "keyword_only": True,
                "zh": "等待中控应答超时秒；默认 600",
                "en": "Response wait timeout seconds; default 600",
            },
        ],
    },
    "go_to_pose": {
        "category": "nav",
        "zh": "定点导航；成功时 data 含底层结果（如 success）",
        "en": "Go to pose; data has backend result (e.g. success)",
        "command": "/mgcs/wheels_nav/nav_goal_pose",
        "example": 'client.go_to_pose(1.0, 2.0, "office_floor1", yaw=0.0)',
        "params": [
            {
                "name": "x",
                "type": "float",
                "default": None,
                "required": True,
                "zh": "目标 X",
                "en": "Target X",
            },
            {
                "name": "y",
                "type": "float",
                "default": None,
                "required": True,
                "zh": "目标 Y",
                "en": "Target Y",
            },
            {
                "name": "map_name",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "地图名称",
                "en": "Map name",
            },
            {
                "name": "z",
                "type": "float",
                "default": 0.0,
                "required": False,
                "keyword_only": True,
                "zh": "目标 Z",
                "en": "Target Z",
            },
            {
                "name": "yaw",
                "type": "float",
                "default": 0.0,
                "required": False,
                "keyword_only": True,
                "zh": "航向角（弧度）",
                "en": "Yaw in radians",
            },
            {
                "name": "frame_id",
                "type": "str",
                "default": "map",
                "required": False,
                "keyword_only": True,
                "zh": "坐标系",
                "en": "Frame id",
            },
            {
                "name": "timeout",
                "type": "int",
                "default": 120,
                "required": False,
                "keyword_only": True,
                "zh": "超时秒",
                "en": "Timeout in seconds",
            },
        ],
    },
    "turning": {
        "category": "nav",
        "zh": "原地旋转；成功时 data 含 turning_code",
        "en": "In-place turn; data has turning_code on success",
        "command": "/mgcs/wheels_nav/turning",
        "example": "client.turning(1)",
        "params": [
            {
                "name": "code",
                "type": "int | str",
                "default": None,
                "required": True,
                "zh": "转向代码",
                "en": "Turning code",
            },
        ],
    },
    "play_tts": {
        "category": "tts",
        "zh": "播放 TTS 文本",
        "en": "Play TTS text",
        "command": "/mgcs/tts/play_tts",
        "example": 'client.play_tts("你好")',
        "params": [
            {
                "name": "text",
                "type": "str",
                "default": None,
                "required": True,
                "zh": "播报文本",
                "en": "Speech text",
            },
            {
                "name": "**extra",
                "type": "Any",
                "default": None,
                "required": False,
                "zh": "其它中控字段透传",
                "en": "Extra MGCS fields pass-through",
            },
        ],
    },
    "on_notify": {
        "category": "lifecycle",
        "zh": "订阅中控主动下发消息",
        "en": "Subscribe to MGCS push/notify messages",
        "command": None,
        "example": "client.on_notify(lambda msg: print(msg))",
        "params": [
            {
                "name": "handler",
                "type": "Callable[[dict], None]",
                "default": None,
                "required": True,
                "zh": "回调函数，参数为消息 dict",
                "en": "Callback receiving message dict",
            },
        ],
    },
    "connect": {
        "category": "lifecycle",
        "zh": "连接中控并鉴权（已连接则跳过）",
        "en": "Connect and authenticate (no-op if already connected)",
        "command": "/mgcs/net/init",
        "example": "client.connect()",
        "params": [],
    },
    "close": {
        "category": "lifecycle",
        "zh": "断开 TCP 并停止心跳",
        "en": "Close TCP and stop heartbeat",
        "command": None,
        "example": "client.close()",
        "params": [],
    },
}


def list_apis(
    *,
    lang: str = "zh",
    category: Optional[str] = None,
    as_text: bool = True,
) -> Any:
    """列出 SDK 支持的方法及中英文描述。

    Args:
        lang: ``zh`` / ``en`` / ``both``（打印时双语）。
        category: 可选过滤：``motion`` / ``hand`` / ``action`` / ``safety`` / ``status`` /
            ``slam`` / ``nav`` / ``tts`` / ``general`` / ``lifecycle``。
        as_text: ``True`` 打印并返回字符串；``False`` 返回 list[dict]。
    """
    rows: list[dict[str, Any]] = []
    for name, meta in API_CATALOG.items():
        if category and meta.get("category") != category:
            continue
        rows.append(
            {
                "name": name,
                "category": meta.get("category"),
                "zh": meta.get("zh"),
                "en": meta.get("en"),
                "command": meta.get("command"),
                "example": meta.get("example"),
            }
        )

    if not as_text:
        return rows

    lines = ["MGCS SDK APIs", "=" * 60]
    for row in rows:
        if lang == "en":
            desc = row["en"]
        elif lang == "both":
            desc = f"{row['zh']} | {row['en']}"
        else:
            desc = row["zh"]
        lines.append(f"- {row['name']:<24} [{row['category']}] {desc}")
    lines.append("")
    lines.append('详情传参: help_api("remote_control") 或 python -m mgcs_sdk help remote_control')
    text = "\n".join(lines)
    print(text)
    return text


def help_api(name: str, *, lang: str = "zh", as_text: bool = True) -> Any:
    """查询某个方法的传参说明。

    Args:
        name: 方法名，如 ``remote_control``。
        lang: ``zh`` / ``en`` / ``both``。
        as_text: ``True`` 打印并返回字符串；``False`` 返回 dict。
    """
    key = name.strip()
    if key.startswith("client."):
        key = key[len("client.") :]
    meta = API_CATALOG.get(key)
    if meta is None:
        known = ", ".join(sorted(API_CATALOG))
        raise KeyError(f"unknown API '{name}'. Known: {known}")

    info = {
        "name": key,
        "category": meta.get("category"),
        "zh": meta.get("zh"),
        "en": meta.get("en"),
        "command": meta.get("command"),
        "example": meta.get("example"),
        "params": list(meta.get("params") or []),
    }
    if not as_text:
        return info

    if lang == "en":
        desc = info["en"]
    elif lang == "both":
        desc = f"{info['zh']}\n  EN: {info['en']}"
    else:
        desc = info["zh"]

    lines = [
        f"API: client.{key}()",
        f"  {desc}",
    ]
    if info["command"]:
        lines.append(f"  MGCS command: {info['command']}")
    if info["example"]:
        lines.append(f"  Example: {info['example']}")
    lines.append("  Parameters:")
    if not info["params"]:
        lines.append("    (none)")
    else:
        for p in info["params"]:
            req = "required" if p.get("required") else "optional"
            default = p.get("default")
            default_s = "" if default is None and p.get("required") else f", default={default!r}"
            if lang == "en":
                pdesc = p.get("en")
            elif lang == "both":
                pdesc = f"{p.get('zh')} | {p.get('en')}"
            else:
                pdesc = p.get("zh")
            lines.append(f"    - {p['name']}: {p['type']} ({req}{default_s})")
            lines.append(f"        {pdesc}")
    text = "\n".join(lines)
    print(text)
    return text


def get_api_names() -> list[str]:
    """返回全部 API 方法名列表。"""
    return list(API_CATALOG.keys())
