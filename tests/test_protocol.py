"""协议编解码单测（依赖 libmgcs_proto.so，不连真实中控）。"""

from mgcs_sdk.tcp.protocol import FrameBuffer, PacketCodec


def test_roundtrip_aes_gcm():
    codec = PacketCodec()
    payload = {
        "command": "/mgcs/net/init",
        "msg_type": "request",
        "request_id": "1abc",
        "data": {"device_name": "ut"},
    }
    pkt = codec.build(payload, device_id="ut")
    assert codec.validate(pkt)
    parsed = codec.parse(pkt)
    assert parsed["command"] == "/mgcs/net/init"
    assert parsed["data"]["device_name"] == "ut"


def test_frame_buffer_split():
    codec = PacketCodec()
    a = codec.build({"command": "a", "msg_type": "request", "request_id": "1", "data": {}}, device_id="ut")
    b = codec.build({"command": "b", "msg_type": "request", "request_id": "2", "data": {}}, device_id="ut")
    buf = FrameBuffer()
    stream = a + b
    mid = len(a) // 2
    frames = buf.feed(stream[:mid]) + buf.feed(stream[mid:])
    assert len(frames) == 2
    assert codec.parse(frames[0])["command"] == "a"
    assert codec.parse(frames[1])["command"] == "b"


def test_ignores_forged_from_id_kwargs():
    codec = PacketCodec()
    payload = {"command": "x", "msg_type": "request", "request_id": "1", "data": {}}
    pkt = codec.build(
        payload,
        device_id="ut",
        from_id=2,  # 企图伪造成 HAND_APP，应被 so 忽略
        to_id=1,
    )
    assert codec.parse(pkt) == payload
