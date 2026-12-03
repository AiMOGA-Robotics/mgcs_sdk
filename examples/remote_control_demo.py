#!/usr/bin/env python3
"""最小遥控示例：共享 client，避免重复建连。"""

import argparse
import time

from mgcs_sdk import MGCSClientConfig, get_client, shutdown_client


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8007)
    p.add_argument("--device-name", default="sdk_demo")
    p.add_argument("--speed", type=float, default=0.15)
    args = p.parse_args()

    cfg = MGCSClientConfig(
        host=args.host,
        port=args.port,
        device_name=args.device_name,
    )
    try:
        client = get_client(cfg)
        print("connected & authenticated")
        client.remote_control(forward=args.speed)
        time.sleep(1.0)
        client.stop_motion_velocity()
        print("stopped")
    finally:
        shutdown_client()


if __name__ == "__main__":
    main()
