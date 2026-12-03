"""共享 client 单测（不连真实中控）。"""

import pytest

from mgcs_sdk import MGCSClient, MGCSClientConfig, MGCSClientConflictError, get_client, shutdown_client


@pytest.fixture(autouse=True)
def _clean_shared():
    shutdown_client()
    yield
    shutdown_client()


def test_get_client_returns_same_instance_without_connect():
    cfg = MGCSClientConfig(host="127.0.0.1", device_name="a")
    c1 = get_client(cfg, connect=False)
    c2 = get_client(connect=False)
    c3 = get_client(cfg, connect=False)
    assert c1 is c2 is c3
    assert c1._is_shared is True


def test_conflict_on_different_config():
    cfg1 = MGCSClientConfig(host="127.0.0.1", device_name="a")
    cfg2 = MGCSClientConfig(host="127.0.0.1", device_name="b")
    get_client(cfg1, connect=False)
    with pytest.raises(MGCSClientConflictError):
        get_client(cfg2, connect=False)


def test_replace_allows_new_config():
    cfg1 = MGCSClientConfig(host="127.0.0.1", device_name="a")
    cfg2 = MGCSClientConfig(host="10.0.0.2", device_name="a")
    c1 = get_client(cfg1, connect=False)
    c2 = get_client(cfg2, connect=False, replace=True)
    assert c2 is not c1
    assert MGCSClient.get_shared() is c2


def test_shared_with_exit_does_not_close():
    cfg = MGCSClientConfig(host="127.0.0.1")
    client = get_client(cfg, connect=False)
    # 不真正 connect，只验证共享实例 __exit__ 不断连/不清空
    client.__exit__(None, None, None)
    assert MGCSClient.get_shared() is client
    assert client._is_shared is True
