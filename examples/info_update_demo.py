#!/usr/bin/env python3
"""订阅中控本体信息上报（/mgcs/info_update）。

中控约每 2 秒向已连接 TCP 客户端推送，SDK 通过 on_notify 接收。
"""

import argparse
import json
import signal
import time

from mgcs_sdk import MGCSClientConfig, get_client, shutdown_client

INFO_UPDATE_COMMAND = "/mgcs/info_update"


def main():
    p = argparse.ArgumentParser(description="订阅 /mgcs/info_update 本体信息上报")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8007)
    p.add_argument("--device-name", default="sdk_info_demo")
    p.add_argument(
        "--duration",
        type=float,
        default=0.0,
        help="监听秒数；0 表示一直监听直到 Ctrl+C",
    )
    p.add_argument(
        "--full",
        action="store_true",
        help="打印完整 JSON；默认只打印摘要字段",
    )
    args = p.parse_args()

    stop = False

    def _on_signal(_sig, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _on_signal)
    signal.signal(signal.SIGTERM, _on_signal)

    count = 0

    def on_msg(msg: dict):
        nonlocal count
        if msg.get("command") != INFO_UPDATE_COMMAND:
            return
        count += 1
        data = msg.get("data") or {}
        print(f"data = {data}")
        if args.full:
            print(json.dumps(msg, ensure_ascii=False, indent=2))
            return
        print(
            f"[{count}] battery={data.get('battery')} "
            f"pose=({data.get('coordinate_x')}, {data.get('coordinate_y')}) "
            f"robot_state={data.get('robot_state')} "
            f"soft_stop={data.get('soft_stop_status')} "
            f"map={data.get('current_map')}"
        )

    cfg = MGCSClientConfig(
        host=args.host,
        port=args.port,
        device_name=args.device_name,
    )
    try:
        client = get_client(cfg)
        client.on_notify(on_msg)
        print(f"connected, listening for {INFO_UPDATE_COMMAND} ...")

        deadline = time.monotonic() + args.duration if args.duration > 0 else None
        while not stop:
            if deadline is not None and time.monotonic() >= deadline:
                break
            time.sleep(0.2)
        print(f"done, received {count} update(s)")
    finally:
        shutdown_client()


if __name__ == "__main__":
    main()
