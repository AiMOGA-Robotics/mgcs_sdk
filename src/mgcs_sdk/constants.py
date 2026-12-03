from enum import IntEnum


class ClientType(IntEnum):
    """TCP 包头 from_id / 客户端身份。"""

    HAND_APP = 2
    AI_BRAIN = 3
    MG_BRAIN = 9


class SystemCode(IntEnum):
    MGCS = 1
    HAND_APP = 2
    AI_BRAIN = 3
    NAVI = 4
    MG_BRAIN = 9


class MessageType(IntEnum):
    TEXT = 0
    AUDIO = 1
    IMAGE = 2
    VIDEO = 3


class HandSide(IntEnum):
    """灵巧手左右（与中控 ``which_hand`` 一致）。"""

    LEFT = 0
    RIGHT = 1


class Command:
    """常用中控 command 路径（与 MGCSCommand 对齐）。"""

    INIT = "/mgcs/net/init"
    HEARTBEAT = "/mgcs/net/heart_beat"
    NETWORK_STATE = "mgcs_network_state"

    REMOTE_CONTROL = "/mgcs/remote_control"
    SOFT_STOP = "/mgcs/action/soft_stop"
    MANUAL_TAKE_OVER = "/mgcs/manual_take_over"

    HAND_OPEN = "/mgcs/hand_control/open"
    HAND_CLOSE = "/mgcs/hand_control/close"
    HAND_SET_FINGERS = "/mgcs/hand_control/set_fingers"

    GET_ACTION_LIBRARIES = "/mgcs/get_action_libraries"
    START_ACTION = "/mgcs/action_lib/start_action"

    BMS_STATE = "/mgcs/bms/bms_state"

    # SLAM
    SLAM_START_MAPPING = "/mgcs/slam/start_mapping"
    SLAM_FINISH_MAPPING = "/mgcs/slam/finish_mapping"
    SLAM_START_LOCALIZATION = "/mgcs/slam/set_localization_mode"

    # 轮式导航
    PATH_RECORD_START = "/mgcs/wheels_nav/path_record_start"
    PATH_RECORD_END = "/mgcs/wheels_nav/path_record_end"
    PATH_RECORD_LIST = "/mgcs/wheels_nav/path_record_list"
    PATH_RECORD_DELETE = "/mgcs/wheels_nav/path_record_delete"
    NAV_FOLLOW_PATH = "/mgcs/wheels_nav/go_follow_path"
    NAV_GO_TO_POSE = "/mgcs/wheels_nav/nav_goal_pose"
    NAV_TURNING = "/mgcs/wheels_nav/turning"

    PLAY_TTS = "/mgcs/tts/play_tts"
