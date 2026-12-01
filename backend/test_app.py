import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock

import app
from app import MOSCOW, is_drive_url, lesson_time, parse_schedule, successful_copy_is_fresh


class SecurityBoundaryTests(unittest.TestCase):
    def test_drive_url_requires_exact_https_host(self):
        self.assertTrue(is_drive_url("https://drive.google.com/file/d/abc/view"))
        self.assertFalse(is_drive_url("http://drive.google.com/file/d/abc/view"))
        self.assertFalse(is_drive_url("https://drive.google.com.attacker.example/file/d/abc/view"))
        self.assertFalse(is_drive_url("https://attacker.example/drive.google.com/file/d/abc/view"))

    def test_pdf_parser_rejects_non_pdf_and_oversized_input(self):
        with self.assertRaisesRegex(RuntimeError, "сигнатуру PDF"):
            parse_schedule(b"not a pdf")
        with mock.patch.object(app, "MAX_PDF_BYTES", 3):
            with self.assertRaisesRegex(RuntimeError, "превышает лимит"):
                parse_schedule(b"%PDF-test")


class BellScheduleTests(unittest.TestCase):
    def test_monday_tuesday_thursday_times(self):
        expected = ("09:35", "10:15")
        for day in (date(2026, 11, 30), date(2026, 12, 1), date(2026, 12, 3)):
            with self.subTest(day=day):
                self.assertEqual(lesson_time(day, 2), expected)

    def test_wednesday_and_friday_times(self):
        expected = ("08:50", "09:30")
        for day in (date(2026, 12, 2), date(2026, 12, 4)):
            with self.subTest(day=day):
                self.assertEqual(lesson_time(day, 2), expected)

    def test_zero_lesson_is_not_scheduled_wednesday_or_friday(self):
        self.assertEqual(lesson_time(date(2026, 12, 2), 0), (None, None))
        self.assertEqual(lesson_time(date(2026, 12, 4), 0), (None, None))

    def test_lesson_eight(self):
        self.assertEqual(lesson_time(date(2026, 12, 1), 8), ("14:40", "15:20"))
        self.assertEqual(lesson_time(date(2026, 12, 2), 8), ("13:55", "14:35"))

    def test_unknown_lesson_has_no_bell_time(self):
        self.assertEqual(lesson_time(date(2026, 12, 1), 9), (None, None))

    def test_weekends_have_no_bell_times(self):
        self.assertEqual(lesson_time(date(2026, 12, 5), 1), (None, None))
        self.assertEqual(lesson_time(date(2026, 12, 6), 1), (None, None))

    def test_weekday_name_can_be_used_without_date(self):
        self.assertEqual(lesson_time("Вторник", 2), ("09:35", "10:15"))

    def test_successful_copy_expiry_is_seven_days(self):
        now = datetime(2026, 12, 1, 12, tzinfo=MOSCOW)
        fresh = {"status": "ok", "updatedAt": (now - timedelta(days=6)).isoformat(), "days": [{}]}
        expired = {"status": "ok", "updatedAt": (now - timedelta(days=8)).isoformat(), "days": [{}]}
        self.assertTrue(successful_copy_is_fresh(fresh, now))
        self.assertFalse(successful_copy_is_fresh(expired, now))

    def test_future_timestamp_is_not_accepted_as_fresh(self):
        now = datetime(2026, 12, 1, 12, tzinfo=MOSCOW)
        future = {"status": "ok", "updatedAt": (now + timedelta(days=1)).isoformat(), "days": [{}]}
        self.assertFalse(successful_copy_is_fresh(future, now))


class FallbackStateTests(unittest.TestCase):
    def test_failed_refresh_publishes_fresh_previous_copy_as_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "schedule.json"
            old = {
                "class": "9Г", "updatedAt": datetime.now(MOSCOW).isoformat(),
                "days": [{"date": "2026-12-01", "lessons": [{"number": 1, "subject": "Физ"}]}],
                "status": "ok", "warnings": []
            }
            output.write_text(json.dumps(old), encoding="utf-8")
            with mock.patch.object(app, "OUT", output), mock.patch.object(
                app, "fetch_pdf", side_effect=RuntimeError("network down")
            ):
                app.main()
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "stale")
            self.assertEqual(result["days"], old["days"])
            self.assertIsNotNone(result["lastAttemptAt"])

    def test_expired_previous_copy_becomes_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "schedule.json"
            old = {
                "class": "9Г",
                "updatedAt": (datetime.now(MOSCOW) - timedelta(days=8)).isoformat(),
                "days": [{"date": "2026-11-23", "lessons": [{"number": 1, "subject": "Физ"}]}],
                "status": "ok"
            }
            output.write_text(json.dumps(old), encoding="utf-8")
            with mock.patch.object(app, "OUT", output), mock.patch.object(
                app, "fetch_pdf", side_effect=RuntimeError("network down")
            ):
                app.main()
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "unavailable")
            self.assertEqual(result["days"], [])

    def test_write_failure_is_not_retried_as_fallback_write(self):
        with mock.patch.object(app, "fetch_pdf", return_value=b"%PDF"), mock.patch.object(
            app, "parse_schedule", return_value=[{
                "date": "2026-12-01", "weekday": "Вторник", "isSchoolDay": True,
                "warnings": [], "lessons": [{"number": 1, "subject": "Физ"}]
            }]
        ), mock.patch.object(app, "write_json", side_effect=OSError("disk full")) as writer:
            with self.assertRaises(OSError):
                app.main()
            self.assertEqual(writer.call_count, 1)


if __name__ == "__main__":
    unittest.main()
