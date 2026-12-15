"""Prepare the chronological Wendover HTTP pilot from the three local CSVs."""

import argparse
import csv
import shutil
import tempfile
from collections import defaultdict
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

START = datetime(2026, 9, 23)
VALIDATION_START = datetime(2026, 10, 2)
TEST_START = datetime(2026, 10, 5)
STOP = datetime(2026, 10, 8)  # Exclusive.
SPLITS = ("train", "validation", "test")
HTTP_JAILS = {
    "apache-403-scan", "apache-404-scan", "wordpress-login",
    "wordpress-xmlrpc", "apache-badbots",
}
COLUMNS = (
    "window_start", "ip_id", "request_count", "unique_paths",
    "count_403", "count_404", "bytes_total", "label",
)


def rows(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(required).difference(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path.name} is missing columns: {', '.join(sorted(missing))}")
        yield from reader


def error_timestamp(value):
    # Apache error logs in this export include fractional seconds.
    if value[:1].isdigit():
        return datetime.fromisoformat(value)
    fmt = "%a %b %d %H:%M:%S.%f %Y" if "." in value else "%a %b %d %H:%M:%S %Y"
    return datetime.strptime(value, fmt)


def time_bounds(path, parse):
    times = (parse(row["timestamp"]) for row in rows(path, ("timestamp",)))
    first = next(times, None)
    if first is None:
        raise ValueError(f"{path.name} has no timestamps")
    earliest = latest = first
    for stamp in times:
        earliest = min(earliest, stamp)
        latest = max(latest, stamp)
    return earliest, latest


def load_bans(path, start, end):
    bans = defaultdict(list)
    for row in rows(path, ("ip_id", "jail", "ban_time", "unban_time")):
        if row["jail"] not in HTTP_JAILS:
            continue
        begin = datetime.fromisoformat(row["ban_time"])
        if row["unban_time"] == "still_banned_at_export":
            if begin > end:
                continue
            finish = end
        else:
            finish = datetime.fromisoformat(row["unban_time"])
            if finish < begin:
                raise ValueError("An HTTP ban ends before it starts")
        if begin <= end and finish >= start:
            bans[row["ip_id"]].append((max(begin, start), min(finish, end)))
    return bans


@dataclass
class Window:
    requests: int = 0
    paths: set[str] = field(default_factory=set)
    forbidden: int = 0
    missing: int = 0
    total_bytes: int = 0
    label: int = 0

    def add(self, row, banned):
        self.requests += 1
        self.paths.add(row["path"])
        self.forbidden += row["status"] == "403"
        self.missing += row["status"] == "404"
        # Apache may render a zero-length body as a dash.
        size = 0 if row["bytes"] == "-" else int(row["bytes"])
        if size < 0:
            raise ValueError("Response bytes cannot be negative")
        self.total_bytes += size
        if banned:
            self.label = 1

    def fields(self):
        return (self.requests, len(self.paths), self.forbidden, self.missing,
                self.total_bytes, self.label)


def prepare(input_dir: Path, output_dir: Path):
    """Write train, validation and test tables and return their aggregate counts."""
    if output_dir.exists() or output_dir.is_symlink():
        raise FileExistsError(f"Output already exists: {output_dir}")

    access = input_dir / "access_log.csv"
    access_start, access_end = time_bounds(access, datetime.fromisoformat)
    error_start, error_end = time_bounds(input_dir / "error_log.csv", error_timestamp)
    start = max(START, access_start, error_start)
    end = min(access_end, error_end)
    if start > end or start >= STOP:
        raise ValueError("The access and error logs have no overlap within the pilot dates")
    bans = load_bans(input_dir / "attack_labels.csv", start, end)

    windows = defaultdict(Window)
    for row in rows(access, ("timestamp", "ip_id", "path", "status", "bytes")):
        stamp = datetime.fromisoformat(row["timestamp"])
        if not start <= stamp <= end or stamp >= STOP:
            continue
        slot = stamp.replace(minute=(stamp.minute // 10) * 10, second=0, microsecond=0)
        ip_id = row["ip_id"]
        banned = any(begin <= stamp <= finish for begin, finish in bans.get(ip_id, ()))
        windows[slot, ip_id].add(row, banned)

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    # Stage on the same filesystem so readers see all three files together.
    stage = Path(tempfile.mkdtemp(prefix=f".{output_dir.name}-", dir=output_dir.parent))
    stats = {}
    try:
        ordered = sorted(windows.items())
        bounds = (START, VALIDATION_START, TEST_START, STOP)
        for name, lower, upper in zip(SPLITS, bounds[:-1], bounds[1:], strict=True):
            counts = {"requests": 0, "windows": 0, "positive_windows": 0}
            with (stage / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(COLUMNS)
                for (slot, ip_id), window in ordered:
                    if lower <= slot < upper:
                        writer.writerow(
                            (slot.isoformat(timespec="seconds"), ip_id, *window.fields())
                        )
                        counts["requests"] += window.requests
                        counts["windows"] += 1
                        counts["positive_windows"] += window.label
            stats[name] = counts
        if output_dir.exists() or output_dir.is_symlink():
            raise FileExistsError(f"Output already exists: {output_dir}")
        stage.rename(output_dir)
    finally:
        with suppress(FileNotFoundError):
            shutil.rmtree(stage)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir", required=True, type=Path, help="Directory with the three CSV exports"
    )
    parser.add_argument(
        "--output-dir", required=True, type=Path, help="New directory for the split CSVs"
    )
    args = parser.parse_args()
    try:
        stats = prepare(args.input_dir, args.output_dir)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Could not prepare Wendover data: {exc}\n")
    for name, counts in stats.items():
        print(f"{name}: {counts['requests']} requests, {counts['windows']} windows, "
              f"{counts['positive_windows']} positive windows")


if __name__ == "__main__":
    main()
