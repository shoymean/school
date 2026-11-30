import unittest
from datetime import date

from app import lesson_time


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

    def test_weekends_have_no_bell_times(self):
        self.assertEqual(lesson_time(date(2026, 12, 5), 1), (None, None))
        self.assertEqual(lesson_time(date(2026, 12, 6), 1), (None, None))


if __name__ == "__main__":
    unittest.main()
