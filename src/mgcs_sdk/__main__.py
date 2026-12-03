"""python -m mgcs_sdk list|help [name]

Examples:
  python -m mgcs_sdk list
  python -m mgcs_sdk list --lang both
  python -m mgcs_sdk help remote_control
"""

from __future__ import annotations

import argparse
import sys

from mgcs_sdk.api_help import help_api, list_apis


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m mgcs_sdk", description="MGCS SDK API help")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List supported APIs")
    p_list.add_argument("--lang", default="zh", choices=["zh", "en", "both"])
    p_list.add_argument("--category", default=None)

    p_help = sub.add_parser("help", help="Show parameters for one API")
    p_help.add_argument("name", help="API name, e.g. remote_control")
    p_help.add_argument("--lang", default="zh", choices=["zh", "en", "both"])

    args = parser.parse_args(argv)
    if args.cmd == "list":
        list_apis(lang=args.lang, category=args.category)
        return 0
    if args.cmd == "help":
        try:
            help_api(args.name, lang=args.lang)
        except KeyError as e:
            print(str(e), file=sys.stderr)
            return 1
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
