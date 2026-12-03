#!/usr/bin/env python3
"""TCP 报文组包/拆包演示（协议实现来自 libmgcs_proto.so）。

用法::

    python3 crypto_demo.py
    python3 crypto_demo.py --device-id sdk_demo
    python3 crypto_demo.py --parse-hex <完整帧 hex>
"""

from __future__ import annotations

import argparse
import base64
import json
import sys

from mgcs_sdk.tcp._native import native_version
from mgcs_sdk.tcp.protocol import PacketCodec

DEFAULT_PAYLOAD = {
    "command": "/mgcs/net/init",
    "msg_type": "request",
    "request_id": "crypto-demo-1",
    "data": {"device_name": "sdk_crypto_demo"},
}


def main() -> int:
    p = argparse.ArgumentParser(description="mgcs_sdk TCP 报文演示（libmgcs_proto.so）")
    p.add_argument("--payload", default=None, help="TCP 明文 JSON payload（默认 init 示例）")
    p.add_argument("--device-id", default="sdk_demo")
    p.add_argument("--parse-hex", default=None, help="解析完整 TCP 帧 (hex)")
    p.add_argument("--parse-b64", default=None, help="解析完整 TCP 帧 (base64)")
    args = p.parse_args()

    print(f"libmgcs_proto version: {native_version()}")
    codec = PacketCodec()

    if args.parse_hex or args.parse_b64:
        packet = (
            bytes.fromhex(args.parse_hex)
            if args.parse_hex
            else base64.b64decode(args.parse_b64)
        )
        payload = codec.parse(packet)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    payload = json.loads(args.payload) if args.payload else dict(DEFAULT_PAYLOAD)
    packet = codec.build(payload, device_id=args.device_id)
    parsed = codec.parse(packet)

    print(f"packet len : {len(packet)}")
    print(f"payload    : {json.dumps(parsed, ensure_ascii=False)}")
    ok = parsed == payload
    print(f"roundtrip  : {ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
