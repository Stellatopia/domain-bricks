"""Operator-only local CLI. The public HTTP surface has no write operation."""

import argparse
import json

from registry import Registry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("database")
    parser.add_argument("expected", type=int)
    parser.add_argument("definition", type=json.loads)
    args = parser.parse_args()
    print(json.dumps(Registry(args.database).publish(args.definition, args.expected)))


if __name__ == "__main__":
    main()
