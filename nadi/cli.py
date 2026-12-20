"""Command line interface.

    python -m nadi assess "3 din se bukhar hai, thand lag rahi hai"
    python -m nadi add Ramesh "seene me dard, saans phool raha hai"
    python -m nadi queue
    python -m nadi next
    python -m nadi done 3
    python -m nadi demo
    python -m nadi serve --port 8000
"""

import argparse
import json
import os
import sys

from .engine import assess
from .parser import parse
from .queue import Queue

LEVEL_MARK = {"URGENT": "[URGENT]", "HIGH": "[HIGH]",
              "MEDIUM": "[MEDIUM]", "LOW": "[LOW]"}
DISCLAIMER = ("Nadi is a triage aid, not a diagnosis. "
              "Clinical judgement always wins.")


def show_assessment(parsed, result, name=None):
    title = f" {name} " if name else " Assessment "
    print(f"\n+--{title}{'-' * max(0, 44 - len(title))}")
    print(f"| {LEVEL_MARK[result.level]}   score {result.score}/100")
    if parsed.symptoms:
        print(f"| symptoms: {', '.join(sorted(parsed.symptoms))}")
    if parsed.negated:
        print(f"| ruled out: {', '.join(sorted(parsed.negated))}")
    if parsed.duration_days:
        print(f"| duration: ~{parsed.duration_days:g} day(s)")
    print("|")
    print("| likely conditions:")
    for cond, prob in result.ranked[:4]:
        bar = "#" * int(prob * 24)
        print(f"|   {cond.name:<28} {prob:5.0%} {bar}")
    print("|")
    print("| why this priority:")
    for reason in result.reasons:
        print(f"|   - {reason}")
    top = result.top[0]
    if top:
        print("|")
        print("| suggested next steps:")
        for step in top.next_steps:
            print(f"|   - {step}")
    print(f"+{'-' * 46}")
    print(DISCLAIMER)


def cmd_assess(args):
    parsed = parse(args.text)
    if args.age:
        parsed.age = args.age
    result = assess(parsed.symptoms, parsed.negated,
                    parsed.duration_days, parsed.severity,
                    parsed.age, parsed.sex)
    show_assessment(parsed, result)


def cmd_add(args):
    parsed = parse(args.text)
    result = assess(parsed.symptoms, parsed.negated,
                    parsed.duration_days, parsed.severity,
                    parsed.age, parsed.sex)
    queue = Queue(args.db)
    pid = queue.add(args.name, parsed, result)
    position = next(p["position"] for p in queue.waiting()
                    if p["id"] == pid)
    show_assessment(parsed, result, name=args.name)
    print(f"\nAdded to queue at position {position} (id {pid}).")
    queue.close()


def cmd_queue(args):
    queue = Queue(args.db)
    waiting = queue.waiting()
    if not waiting:
        print("Queue is empty.")
        return
    print(f"\n{'#':<4}{'patient':<16}{'level':<10}{'score':<8}"
          f"{'waiting':<10}likely")
    print("-" * 72)
    for p in waiting:
        print(f"{p['position']:<4}{p['name']:<16}"
              f"{LEVEL_MARK[p['level']]:<10}"
              f"{p['effective_score']:<8}{p['waited_min']}m"
              f"{'':<7}{p['top_condition'] or '-'}")
    queue.close()


def cmd_next(args):
    queue = Queue(args.db)
    patient = queue.next_patient()
    if not patient:
        print("Nobody waiting.")
        return
    print(f"\nNext: {patient['name']} "
          f"({LEVEL_MARK[patient['level']]}, "
          f"score {patient['effective_score']}, "
          f"waiting {patient['waited_min']}m)")
    for reason in patient["reasons"]:
        print(f"  - {reason}")
    print(f"\nWhen done:  python -m nadi done {patient['id']}")
    queue.close()


def cmd_done(args):
    queue = Queue(args.db)
    print("Marked done." if queue.mark_done(args.id)
          else f"No patient with id {args.id}.")
    queue.close()


def cmd_demo(args):
    path = os.path.join(os.path.dirname(__file__), "..", "data",
                        "sample_patients.json")
    with open(path) as f:
        samples = json.load(f)
    queue = Queue(":memory:")
    print("Loading sample patients into a demo queue...")
    for sample in samples:
        parsed = parse(sample["text"])
        result = assess(parsed.symptoms, parsed.negated,
                        parsed.duration_days, parsed.severity,
                        parsed.age, parsed.sex)
        queue.add(sample["name"], parsed, result)
    print("\nQueue after everyone arrives (note the order is NOT "
          "arrival order):")
    for p in queue.waiting():
        print(f"  {p['position']}. {p['name']:<12} "
              f"{LEVEL_MARK[p['level']]:<10} "
              f"score {p['score']:<6} {p['top_condition']}")
    print("\nFull assessment for the first patient in line:")
    first = queue.next_patient()
    parsed = parse(first["raw_text"])
    result = assess(parsed.symptoms, parsed.negated,
                    parsed.duration_days, parsed.severity,
                    parsed.age, parsed.sex)
    show_assessment(parsed, result, name=first["name"])
    queue.close()


def cmd_serve(args):
    from .dashboard import serve
    serve(args.db, args.port, args.host)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="nadi",
        description="Offline AI triage companion for rural health workers")
    parser.add_argument("--db", default="nadi.db",
                        help="sqlite queue file (default nadi.db)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("assess", help="assess symptoms, don't queue")
    p.add_argument("text")
    p.add_argument("--age", type=int)
    p.set_defaults(func=cmd_assess)

    p = sub.add_parser("add", help="assess and add a patient to the queue")
    p.add_argument("name")
    p.add_argument("text")
    p.set_defaults(func=cmd_add)

    sub.add_parser("queue", help="show the waiting queue") \
        .set_defaults(func=cmd_queue)
    sub.add_parser("next", help="who should be seen next") \
        .set_defaults(func=cmd_next)

    p = sub.add_parser("done", help="mark a patient as seen")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_done)

    sub.add_parser("demo", help="run the sample-patient demo") \
        .set_defaults(func=cmd_demo)

    p = sub.add_parser("serve", help="start the web dashboard")
    p.add_argument("--port", type=int, default=None)
    p.add_argument("--host", default=None,
                   help="default 127.0.0.1 (or NADI_HOST)")
    p.set_defaults(func=cmd_serve)

    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
