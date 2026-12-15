"""The CLI host: registers each slice's command, one line each."""

import argparse
from collections.abc import Sequence

from features.import_questions import cli as import_questions_cli
from shared.deps import AppDeps


def build_parser(deps: AppDeps) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m bootstrap.cli")
    subparsers = parser.add_subparsers(required=True, metavar="COMMAND")
    import_questions_cli.register(subparsers, deps)
    return parser


def main(argv: Sequence[str], deps: AppDeps) -> int:
    """Run one command and return its exit code. Each command sets `run` to its function."""
    args = build_parser(deps).parse_args(argv)
    return args.run(args)
