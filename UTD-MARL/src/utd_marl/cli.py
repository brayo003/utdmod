"""Small command-line entry point for installation and config checks."""
from __future__ import annotations

import argparse
import json

from .config import CONFIG_NAMES, config_summary, load_config, validate_config
from .substrate import canonical_digests
from . import __version__


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="utd-marl")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("info")
    p_cfg = sub.add_parser("config")
    p_cfg.add_argument("name", choices=CONFIG_NAMES)
    args = parser.parse_args(argv)
    if args.command == "info" or args.command is None:
        out = {"version": __version__, "canonical_digests": canonical_digests()}
        print(json.dumps(out, indent=2, sort_keys=True))
        return 0
    if args.command == "config":
        cfg = load_config(args.name)
        validate_config(cfg, allow_experimental=(args.name == "experimental"))
        print(json.dumps(config_summary(args.name), indent=2, sort_keys=True))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
