"""Exercise the Wendover pilot through its public CLI using synthetic logs."""

import csv
import subprocess
import sys
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "prepare_wendover.py"
ACCESS = (
    "timestamp ip_id method path protocol status bytes referrer user_agent "
    "ip_ever_flagged_by_fail2ban"
)
ERROR = "timestamp module ip_id message ip_ever_flagged_by_fail2ban"
BANS = "ban_time unban_time ip_id jail category"
OUTPUT = "window_start ip_id request_count unique_paths count_403 count_404 bytes_total label"
DAY = "2026-09-25T"
SPLITS = ("train", "validation", "test")


def visit(time, ip="A", path="/a", status=200, size=10):
    return (time, ip, "GET", path, "HTTP/1.1", status, size, "-", "test", "True")


def ban(start, stop, ip="A", jail="apache-403-scan", category="forbidden_path_scan"):
    return (start, stop, ip, jail, category)


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields.split())
        writer.writerows(rows)


class WendoverPilotTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.output = self.folder / "out"

    def inputs(self, visits, bans=(), errors=("2026-09-23T00:00:00", "2026-10-07T23:59:59")):
        write_csv(self.folder / "access_log.csv", ACCESS, visits)
        stamps = [datetime.fromisoformat(t).strftime("%a %b %d %H:%M:%S.%f %Y") for t in errors]
        error_rows = [(stamp, "core", "X", "-", "False") for stamp in stamps]
        write_csv(self.folder / "error_log.csv", ERROR, error_rows)
        write_csv(self.folder / "attack_labels.csv", BANS, bans)

    def invoke(self, output=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--input-dir", str(self.folder),
             "--output-dir", str(output or self.output)],
            capture_output=True, text=True,
        )

    def build(self):
        proc = self.invoke()
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def rows(self, split="train"):
        with (self.output / f"{split}.csv").open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, OUTPUT.split())
            return list(reader)

    def test_duplicate_requests_and_features(self):
        a = visit(DAY + "12:09:59", path="/x", status=403, size=7)
        b = visit(DAY + "12:01:00", path="/y", status=404, size=11)
        self.inputs([a, b, a, visit(DAY + "12:10:00", size=19)])
        self.build()
        first, second = self.rows()
        expected = [DAY + "12:00:00", "A", "3", "2", "2", "1", "25", "0"]
        self.assertEqual(list(first.values()), expected)
        self.assertEqual((second["window_start"], second["request_count"]), (DAY + "12:10:00", "1"))

    def test_both_ban_endpoints_are_inclusive(self):
        times = ["09:59:59", "10:00:00", "10:10:00", "10:20:00"]
        self.inputs([visit(DAY + t) for t in times], [ban(DAY + times[1], DAY + times[2])])
        self.build()
        self.assertEqual([r["label"] for r in self.rows()], ["0", "1", "1", "0"])

    def test_overlapping_bans_and_a_later_unbanned_request(self):
        visits = [visit(DAY + "07:04:00", size="-"), visit(DAY + "07:08:00", size=5)]
        bans = [
            ban(DAY + "07:02:00", DAY + "07:05:00"),
            ban(DAY + "07:03:00", DAY + "07:06:00"),
        ]
        self.inputs(visits, bans)
        self.build()
        window, = self.rows()
        self.assertEqual((window["request_count"], window["bytes_total"], window["label"]),
                         ("2", "5", "1"))

    def test_label_requires_a_request_from_same_ip_during_ban(self):
        visits = [visit(DAY + "08:01:00"), visit(DAY + "08:05:00", "B"), visit(DAY + "08:09:00")]
        self.inputs(visits, [ban(DAY + "08:04:00", DAY + "08:06:00")])
        self.build()
        self.assertEqual([(r["ip_id"], r["label"]) for r in self.rows()], [("A", "0"), ("B", "0")])

    def test_ssh_and_recidive_are_excluded_and_open_http_ban_is_kept(self):
        when = DAY + "09:00:00"
        bans = [
            ban(DAY + "08:00:00", "still_banned_at_export", "A", "sshd", "ssh_bruteforce"),
            ban(DAY + "08:00:00", "still_banned_at_export", "B",
                "recidive", "repeat_offender_escalation"),
            ban("2026-09-01T08:00:00", "still_banned_at_export", "C"),
        ]
        self.inputs([visit(when, ip) for ip in "CBA"], bans)
        self.build()
        expected = [("A", "0"), ("B", "0"), ("C", "1")]
        self.assertEqual([(r["ip_id"], r["label"]) for r in self.rows()], expected)

    def test_coverage_clips_access_at_exact_error_timestamps(self):
        times = ["10:00:00", "10:00:01", "10:10:00", "10:10:01"]
        errors = (DAY + "10:00:00.500000", DAY + "10:10:00")
        self.inputs([visit(DAY + t, t) for t in times], errors=errors)
        self.build()
        self.assertEqual([r["ip_id"] for r in self.rows()], times[1:3])

    def test_chronological_split_boundaries_and_pilot_date_range(self):
        times = ["2026-09-22T23:59:59", "2026-09-23T00:00:00", "2026-10-01T23:59:59",
                 "2026-10-02T00:00:00", "2026-10-04T23:59:59", "2026-10-05T00:00:00",
                 "2026-10-07T23:59:59", "2026-10-08T00:00:00"]
        self.inputs([visit(t, str(i)) for i, t in enumerate(times)], errors=(times[0], times[-1]))
        self.build()
        by_split = [[r["ip_id"] for r in self.rows(split)] for split in SPLITS]
        self.assertEqual(by_split, [["1", "2"], ["3", "4"], ["5", "6"]])

    def test_input_order_does_not_change_output(self):
        visits = [visit(DAY + "10:01:00", ip) for ip in ("Z", "A")]
        visits.append(visit(DAY + "09:55:00"))
        self.inputs(visits)
        self.build()
        other = self.folder / "second"
        self.inputs(list(reversed(visits)))
        proc = self.invoke(other)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for split in SPLITS:
            name = f"{split}.csv"
            self.assertEqual((self.output / name).read_bytes(), (other / name).read_bytes())

    def test_existing_output_is_preserved(self):
        self.inputs([visit(DAY + "10:00:00")])
        self.output.mkdir()
        old_result = self.output / "train.csv"
        old_result.write_text("existing result", encoding="utf-8")
        self.assertNotEqual(self.invoke().returncode, 0)
        self.assertEqual(old_result.read_text(encoding="utf-8"), "existing result")
        self.assertEqual(list(self.output.iterdir()), [old_result])

    def test_bad_input_does_not_publish_partial_outputs(self):
        self.inputs([visit(DAY + "10:00:00"), visit("bad-timestamp")])
        self.assertNotEqual(self.invoke().returncode, 0)
        self.assertFalse(self.output.exists())
