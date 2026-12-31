"""Shared validation and a deterministic command line for a single experiment."""

import argparse
import json
import math
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value, low=None, high=None):
    require(
        type(value) in (float, int) and math.isfinite(value), "Expected finite number"
    )
    require(low is None or value >= low, f"Value below {low}")
    require(high is None or value <= high, f"Value above {high}")
    return value


def label(text):
    require(
        isinstance(text, str) and 0 < len(text.strip()) <= 2000,
        "Expected nonempty text up to 2000 characters",
    )
    return text.strip()


def items(value, minimum=1, maximum=2000):
    require(
        isinstance(value, list) and minimum <= len(value) <= maximum,
        f"Expected {minimum}..{maximum} items",
    )
    return value


def flag(value):
    require(type(value) is bool, "Expected true or false")
    return value


def cli(evaluate):
    parser = argparse.ArgumentParser(description=evaluate.__doc__)
    parser.add_argument("experiment", help="JSON file, or - for standard input")
    args = parser.parse_args()
    try:
        if args.experiment == "-":
            data = json.load(sys.stdin)
        else:
            with open(args.experiment, encoding="utf8") as fp:
                data = json.load(fp)
        print(json.dumps(evaluate(data), indent=2, allow_nan=False, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError, ArithmeticError) as error:
        parser.error(str(error))
