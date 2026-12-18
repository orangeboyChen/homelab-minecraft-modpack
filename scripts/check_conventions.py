#!/usr/bin/env python3
# File: scripts/check_conventions.py
# Created: 2026-12-18
# Description: Enforces English Conventional Commit subjects and PR titles.

import argparse
import re
import subprocess


SUBJECT_RE = re.compile(
    r"^(feat|fix|docs|test|refactor|perf|chore|ci|build|style|revert)"
    r"(\([a-z0-9-]+\))?(!)?: [A-Za-z][\x20-\x7e]*$"
)


def valid_subject(subject):
    return bool(SUBJECT_RE.fullmatch(subject))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--title", required=True)
    args = parser.parse_args()
    subjects = subprocess.run(
        ["git", "log", "--format=%s", f"{args.base}..{args.head}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    failures = [subject for subject in [args.title, *subjects] if not valid_subject(subject)]
    if failures:
        parser.exit(1, "Non-English or non-Conventional subject(s):\n" + "\n".join(failures) + "\n")
    print(f"Checked PR title and {len(subjects)} commit subject(s)")


if __name__ == "__main__":
    main()
