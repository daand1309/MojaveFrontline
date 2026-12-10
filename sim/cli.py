"""Command line harness for the reference kernel."""

from __future__ import annotations

import argparse
import json

from .data import dataset
from .engine import World


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mojave-sim")
    sub = ap.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("new", help="create a campaign snapshot")
    n.add_argument("--seed", type=int, default=12345)
    n.add_argument("--out", default="checkpoints/campaign.json")

    r = sub.add_parser("run", help="advance N ticks (4 per day)")
    r.add_argument("state")
    r.add_argument("ticks", type=int)
    r.add_argument("--out")

    p = sub.add_parser("report", help="print world report")
    p.add_argument("state")

    e = sub.add_parser("events", help="print event ledger")
    e.add_argument("state")
    e.add_argument("-n", type=int, default=20)

    a = sub.add_parser("attack", help="order an assault (debug)")
    a.add_argument("state")
    a.add_argument("attacker")
    a.add_argument("defender")
    a.add_argument("region")
    a.add_argument("--strength", type=float, default=None)

    args = ap.parse_args(argv)
    if args.cmd == "new":
        w = World.new(args.seed, dataset())
        w.save(args.out)
        print(w.report())
        print(f"\nsaved {args.out}")
        return 0

    w = World.load(args.state)
    if args.cmd == "run":
        w.tick(args.ticks)
        if args.out:
            w.save(args.out)
        print(w.report())
    elif args.cmd == "report":
        print(w.report())
    elif args.cmd == "events":
        for ev in w.s["events"][-args.n:]:
            print(f"[{ev['day']:6.2f}] {ev['type']:<10} {ev['text']}")
    elif args.cmd == "attack":
        op = w.launch(args.attacker, args.defender, args.region, args.strength)
        print(json.dumps(op, indent=1) if op else "operation refused")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
