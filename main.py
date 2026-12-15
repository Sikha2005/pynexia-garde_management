"""Entry point for the Student Grade Management System (GUI or Terminal CLI)."""

from __future__ import annotations

import argparse
from typing import List, Optional

from gui import run_gui
from terminal_ui import run_terminal_cli


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Student Grade Management System")
    parser.add_argument(
        "--mode",
        choices=("gui", "terminal"),
        default="gui",
        help="Interface mode: 'gui' (default) or 'terminal'.",
    )
    parser.add_argument(
        "--file",
        default=None,
        help="Optional path to grades JSON file (defaults to grades.json in project folder).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Populate demo student records on startup if not already present.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> None:
    args = parse_args(argv)
    if args.mode == "terminal":
        run_terminal_cli(file_path=args.file, load_demo=args.demo)
    else:
        run_gui(file_path=args.file, load_demo=args.demo)


if __name__ == "__main__":
    main()
