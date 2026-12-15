"""Zero-dependency CLI for cn2-dev/nanocore."""

import argparse
import json
import sys

from .backends import build_backend_command, list_backends
from .ffi import Config, NanocoreFFI
from .router import TieredRouter


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nanocore", description="cn2-dev/nanocore deterministic runtime CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list-backends", help="List supported pluggable worker backends")
    sub.add_parser("status", help="Show C11 core status and ABI readiness")

    run_p = sub.add_parser("run-bounded", help="Route and meter a bounded execution")
    run_p.add_argument("--tokens", type=int, required=True, help="Input token count")
    run_p.add_argument("--budget", type=int, default=5000, help="Budget in microcredits")
    run_p.add_argument("--model", type=str, default="model.gguf", help="Model path or daemon command")

    args = parser.parse_args(argv)

    if args.command == "list-backends":
        for b in list_backends():
            print(f"{b.name:12s} {b.binary:14s} {' '.join(b.default_flags)}")
        return 0

    if args.command == "status":
        ffi = NanocoreFFI()
        gov = ffi.create_governor(Config(64 * 1024 * 1024, 128 * 1024 * 1024, 10000, 5000))
        try:
            rem = ffi.remaining_budget(gov)
            print(json.dumps({"status": "ok", "remaining_microcredits": rem}))
        finally:
            ffi.destroy_governor(gov)
        return 0

    if args.command == "run-bounded":
        ffi = NanocoreFFI()
        gov = ffi.create_governor(Config(64 * 1024 * 1024, 128 * 1024 * 1024, args.budget, 5000))
        try:
            router = TieredRouter()
            decision = router.route(args.tokens, ffi.remaining_budget(gov))
            ffi.record_usage(gov, 1000, 1024 * 1024, args.tokens, 64, decision.estimated_microcredits)
            cmd = build_backend_command(decision.backend, args.model)
            meter = ffi.get_meter(gov)
            print(
                json.dumps(
                    {
                        "tier": decision.tier,
                        "backend": decision.backend,
                        "command": cmd,
                        "microcredits_spent": meter.microcredits_spent,
                        "remaining_microcredits": ffi.remaining_budget(gov),
                    }
                )
            )
        finally:
            ffi.destroy_governor(gov)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
