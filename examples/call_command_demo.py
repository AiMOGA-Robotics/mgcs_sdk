#!/usr/bin/env python3
"""通用 command 调用示例：展示二开如何透传任意中控 API。"""

import argparse
import json

from mgcs_sdk import MGCSClient, MGCSClientConfig


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--command", required=True, help="如 /mgcs/bms/bms_state")
    p.add_argument("--data", default="{}", help="JSON data 对象")
    args = p.parse_args()

    cfg = MGCSClientConfig(host=args.host, device_name="sdk_call")
    with MGCSClient(cfg) as client:
        resp = client.call(args.command, json.loads(args.data))
        print(json.dumps(resp, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
