"""Shared helpers for reading Unicode Character Database files.

The table generators import this module. It holds no Unicode data itself: the
version is read from the headers of the downloaded files, so moving to a new
Unicode version never needs an edit here.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
UCD_DIR = REPO_ROOT / "_development" / "data" / "ucd"
DATA_DIR = REPO_ROOT / "src" / "data"


def ucd_version():
    """Return the Unicode version of the downloaded files, e.g. "18.0.0"."""
    with open(UCD_DIR / "LineBreak.txt", encoding="utf-8") as f:
        match = re.match(r"# LineBreak-(\d+\.\d+\.\d+)\.txt", f.readline())
    if match is None:
        raise SystemExit("LineBreak.txt has no version header; download the UCD files again.")
    return match.group(1)


def parse_property(filename, field=1, name=None):
    """Map each value in a UCD property file to its list of (start, end) ranges.

    `name` keeps only the lines whose second field is that property, for files
    that hold several properties; `field` is then where the value is.
    """
    out = {}
    with open(UCD_DIR / filename, encoding="utf-8") as f:
        for line in f:
            parts = [p.strip() for p in line.split("#", 1)[0].split(";")]
            if len(parts) <= field or (name is not None and parts[1] != name):
                continue
            first, _, last = parts[0].partition("..")
            out.setdefault(parts[field], []).append((int(first, 16), int(last or first, 16)))
    return out


def general_categories():
    """Map each General_Category to its set of code points (Cn is left out)."""
    out = {}
    range_start = None
    with open(UCD_DIR / "UnicodeData.txt", encoding="utf-8") as f:
        for line in f:
            fields = line.split(";")
            cp = int(fields[0], 16)
            if fields[1].endswith(", First>"):
                range_start = cp
                continue
            start = cp if range_start is None else range_start
            range_start = None
            out.setdefault(fields[2], set()).update(range(start, cp + 1))
    return out


def code_points(ranges):
    return {cp for start, end in ranges for cp in range(start, end + 1)}


def to_ranges(cps):
    """Compress code points to sorted, merged (start, end) ranges."""
    out = []
    for cp in sorted(cps):
        if out and cp == out[-1][1] + 1:
            out[-1][1] = cp
        else:
            out.append([cp, cp])
    return [tuple(r) for r in out]


def value_ranges(values):
    """Turn {value: ranges} into one sorted list of (start, end, value)."""
    out = []
    for value, ranges in values.items():
        out.extend((start, end, value) for start, end in to_ranges(code_points(ranges)))
    return sorted(out)
