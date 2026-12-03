from mgcs_sdk import get_api_names, help_api, list_apis


def test_list_apis_structured():
    rows = list_apis(as_text=False)
    names = {r["name"] for r in rows}
    assert "remote_control" in names
    assert "soft_stop" in names
    assert set(get_api_names()) == names


def test_help_api_remote_control():
    info = help_api("remote_control", as_text=False)
    assert info["name"] == "remote_control"
    param_names = [p["name"] for p in info["params"]]
    assert param_names == ["forward", "lateral", "angular"]
    assert info["params"][0]["zh"]
    assert info["params"][0]["en"]


def test_help_api_hand():
    open_info = help_api("hand_open", as_text=False)
    close_info = help_api("hand_close", as_text=False)
    set_info = help_api("hand_set_fingers", as_text=False)
    assert open_info["command"] == "/mgcs/hand_control/open"
    assert close_info["command"] == "/mgcs/hand_control/close"
    assert set_info["command"] == "/mgcs/hand_control/set_fingers"
    assert open_info["params"][0]["name"] == "which_hand"


def test_normalize_which_hand():
    from mgcs_sdk import HandSide
    from mgcs_sdk.client import MGCSClient

    assert MGCSClient._normalize_which_hand(HandSide.RIGHT) == 1
    assert MGCSClient._normalize_which_hand("left") == 0
    assert MGCSClient._normalize_which_hand(1) == 1


def test_hand_set_fingers_payload_build():
    from mgcs_sdk.client import MGCSClient, MGCSClientConfig

    # 不真正连中控，只校验参数拼装逻辑（通过 mock call）
    client = MGCSClient(
        MGCSClientConfig(host="127.0.0.1"),
        _shared=False,
    )
    captured = {}

    def _fake_call(command, data=None, **kwargs):
        captured["command"] = command
        captured["data"] = data
        return {"code": 0}

    client.call = _fake_call  # type: ignore
    client.hand_set_fingers(positions=[1, 2, 3, 4, 5, 6], torque=400)
    assert captured["command"] == "/mgcs/hand_control/set_fingers"
    assert captured["data"]["positions"] == [1, 2, 3, 4, 5, 6]
    assert captured["data"]["torque"] == 400

    client.hand_set_fingers(index_pos=1500, pinky_pos=200)
    assert captured["data"]["positions"] == [0, 0, 1500, 0, 0, 200]


def test_help_api_action_library():
    info = help_api("get_action_libraries", as_text=False)
    assert info["command"] == "/mgcs/get_action_libraries"
    start = help_api("start_action", as_text=False)
    assert start["command"] == "/mgcs/action_lib/start_action"
    assert "get_task_status" not in get_api_names()
    assert "interrupt_task" not in get_api_names()
    assert "stop_robot_motion" not in get_api_names()


def test_action_library_payload_build():
    from mgcs_sdk.client import MGCSClient, MGCSClientConfig

    client = MGCSClient(
        MGCSClientConfig(host="127.0.0.1"),
        _shared=False,
    )
    captured = {}

    def _fake_call(command, data=None, **kwargs):
        captured["command"] = command
        captured["data"] = data
        return {"code": 0, "data": {}}

    client.call = _fake_call  # type: ignore
    client.get_action_libraries("zh")
    assert captured["command"] == "/mgcs/get_action_libraries"
    assert captured["data"]["language"] == "zho"

    client.start_action("hello1")
    assert captured["command"] == "/mgcs/action_lib/start_action"
    assert captured["data"]["action_name"] == "hello1"
