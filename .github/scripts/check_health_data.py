#!/usr/bin/env python3
"""Fail if commits contain likely health or personal data. Never prints the matched text.

Usage: check_health_data.py [REVISION_RANGE]   (default: HEAD, the whole history)
"""
import re
import subprocess
import sys
from pathlib import PurePosixPath

EXPORTS = {".csv", ".tsv", ".xls", ".xlsx", ".numbers", ".ods", ".db", ".sqlite", ".sqlite3"}
CAPTURES = {".pcap", ".pcapng", ".cap", ".bin", ".hex", ".log", ".dmp"}
# The word on its own: "not synthetic", "non-synthetic" and folder names do not count.
MARKER = re.compile(r"(?<![\w/\\-])(?<!not )(?<!non )synthetic(?![\w/\\-])", re.I)

HISTORY_HEADER = re.compile(r"time\W{1,5}kind\W{1,5}value\W{1,5}unit\W{1,5}pulse\W{1,5}device\W{1,5}serial", re.I)
# Start of a VivaChek reply, whether written as plain hex, with separators, or with 0x or \x prefixes.
_SEP = r"(?:\\x|0x|[\s,:_-])*"
METER_REPLY = re.compile(_SEP.join(["7b", "01", "20", "01", "10"]), re.I)
# Not preceded by a name, so web addresses and project folders called "home" are allowed.
HOME_PATH = re.compile(r"(?:(?<![\w.-])/(?:Users|home)|[A-Za-z]:\\{1,2}Users)[/\\]{1,2}(?!runner(?:admin)?\b|you\b|user\b|name\b)\w")
EMAIL = re.compile(r"(?<![\w.+-])(?!git@github\.com\b)[\w.+-]+@([\w-]+(?:\.[\w-]+)*\.[a-z]{2,})\b", re.I)
SAFE_EMAIL_DOMAINS = ("users.noreply.github.com", "example.com", "example.net", "example.org")


def has_email(text):
    return any(m[1].lower() not in SAFE_EMAIL_DOMAINS for m in EMAIL.finditer(text))


def problems(path, data):
    """Return the reasons this file must not be published."""
    suffixes = {s.lower() for s in PurePosixPath(path).suffixes}
    # Without the zero bytes, UTF-16 text (common on Windows) reads like any other.
    text = data.replace(b"\0", b"").decode("utf-8", "replace")
    marked = bool(MARKER.search("\n".join(text.splitlines()[:5])))
    found = []
    if suffixes & EXPORTS:
        found.append("looks like an exported history")
    if HISTORY_HEADER.search(text):
        found.append("contains the header of a Libretita history")
    if suffixes & CAPTURES and not marked:
        found.append("is a capture without the synthetic marker")
    if (METER_REPLY.search(text) or bytes([123, 1, 32, 1, 16]) in data) and not marked:
        found.append("contains a meter reply without the synthetic marker")
    if has_email(path):
        found.append("has an email address in its name")
    if HOME_PATH.search(text):
        found.append("contains a path from someone's home folder")
    if has_email(text):
        found.append("contains an email address")
    return found


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE).stdout


def committed_files(revisions):
    """Yield (commit, path, content) for every version added in the range, even if deleted later."""
    seen = set()
    for commit in git("rev-list", revisions).decode().split():
        listing = git("diff-tree", "--root", "--no-commit-id", "-r", "-m", "-z", "--no-renames", commit)
        fields = listing.decode("utf-8", "surrogateescape").split("\0")[:-1]
        for meta, path in zip(fields[::2], fields[1::2]):
            _, mode, _, blob, status = meta.split()
            if status == "D" or mode == "160000" or (blob, path) in seen:
                continue
            seen.add((blob, path))
            yield commit, path, git("cat-file", "blob", blob)


def main(argv):
    if len(argv) > 1:
        print("Pass a single revision range, for example origin/main..HEAD")
        return 2
    if git("rev-parse", "--is-shallow-repository").strip() == b"true":
        print("This clone does not have the whole history. Run: git fetch --unshallow")
        return 2
    failed = False
    count = 0
    for commit, path, data in committed_files(argv[0] if argv else "HEAD"):
        count += 1
        for reason in problems(path, data):
            failed = True
            print(f"{commit[:7]} {'(name withheld)' if has_email(path) else ascii(path)}: {reason}")
    if failed:
        print("\nIf any of this is real, do not copy it anywhere. Read docs/health-data.md for what to do.")
        return 1
    if not count and not git("rev-list", argv[0] if argv else "HEAD"):
        print("No commits were checked. Is the revision range right?")
        return 1
    print(f"Checked {count} file versions: nothing suspicious. Screenshots and free text still need a person.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
