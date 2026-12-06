"""Find missing frame ranges and duplicate indices in numbered image names."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

_MAX_DIGITS = 18


def frame_number(raw: str) -> int:
    if not re.fullmatch(rf"[0-9]{{1,{_MAX_DIGITS}}}", raw):
        raise argparse.ArgumentTypeError(f"expected 1 to {_MAX_DIGITS} decimal digits")
    return int(raw)


def extension(raw: str) -> str:
    raw = raw.removeprefix(".")
    if not re.fullmatch(r"[a-zA-Z0-9]+", raw):
        raise argparse.ArgumentTypeError("expected an extension such as png")
    return raw.lower()


def collect(directory: Path, prefix: str, ext: str) -> dict[int, list[str]]:
    """Collect numbers from direct, regular-file children; never read the images."""
    frames: dict[int, list[str]] = {}
    pattern = re.compile(rf"{re.escape(prefix)}([0-9]+)\.([a-zA-Z0-9]+)")
    with os.scandir(directory) as entries:
        for entry in entries:
            match = pattern.fullmatch(entry.name)
            if not match or match[2].lower() != ext or not entry.is_file(follow_symlinks=False):
                continue
            if len(match[1]) > _MAX_DIGITS:
                raise ValueError(
                    f"frame number in {json.dumps(entry.name)} exceeds {_MAX_DIGITS} digits"
                )
            frames.setdefault(int(match[1]), []).append(entry.name)
    for names in frames.values():
        names.sort()
    return frames


def missing_ranges(indices: list[int], start: int, end: int) -> list[tuple[int, int]]:
    """Return inclusive sorted gaps without walking every missing frame."""
    result = []
    current = start
    for number in indices:
        if start <= number <= end:
            if number > current:
                result.append((current, number - 1))
            current = number + 1
    if current <= end:
        result.append((current, end))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--prefix", required=True, help="literal name before the digits")
    parser.add_argument("--ext", type=extension, default="png", help="extension (default: png)")
    parser.add_argument("--start", type=frame_number, help="first expected index (inclusive)")
    parser.add_argument("--end", type=frame_number, help="last expected index (inclusive)")
    args = parser.parse_args(argv)
    if (args.start is None) != (args.end is None):
        parser.error("--start and --end must be used together")
    if args.start is not None and args.start > args.end:
        parser.error("--start cannot exceed --end")
    try:
        frames = collect(args.directory, args.prefix, args.ext)
    except (OSError, ValueError) as exc:
        print(f"Cannot scan {str(args.directory)!r}: {exc}", file=sys.stderr)
        return 2
    indices = sorted(frames)
    if not indices and args.start is None:
        print("No matching frames.", file=sys.stderr)
        return 1
    start, end = (indices[0], indices[-1]) if args.start is None else (args.start, args.end)
    gaps = missing_ranges(indices, start, end)
    found_issue = bool(gaps)
    for low, high in gaps:
        print(f"MISSING {low}" if low == high else f"MISSING {low}-{high}")
    for number in indices:
        names = frames[number]
        if not start <= number <= end:
            print(f"OUT OF RANGE {number}: {json.dumps(names)}")
            found_issue = True
        if len(names) > 1:
            print(f"DUPLICATE {number}: {json.dumps(names)}")
            found_issue = True
    if not found_issue:
        print(f"Complete sequence: {len(indices)} frames ({start}-{end}).")
    return int(found_issue)


if __name__ == "__main__":
    raise SystemExit(main())
