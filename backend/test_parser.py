import unittest
from unittest import mock

import app

PAGE_TEXT = "РАСПИСАНИЕ на 1 декабря 2026 уч.г. Вторник\n9А 9Б 9В 9Г 10А 10Б 11А 11Б"


def w(x0, y0, text):
    return (x0, y0, x0 + 6 * len(text), y0 + 9, text, 0, 0, 0)


class FakePage:
    class rect:
        height = 842.0

    def __init__(self, words, text=PAGE_TEXT):
        self._words, self._text = words, text

    def get_text(self, kind, sort=False):
        return self._words if kind == "words" else self._text


def parse(pages):
    with mock.patch.object(app.fitz, "open", return_value=pages):
        return app.parse_schedule(b"%PDF")


# Заголовки колонок: 9Г начинается на x=253.3, соседняя 10А на x=314.5.
HEADER = [w(70.1, 524.1, "9А"), w(253.3, 524.1, "9Г"), w(314.5, 524.1, "10А")]
NUMBERS = [w(41.8, y, str(n)) for n, y in
           ((0, 538.3), (1, 552.7), (2, 576.7), (3, 600.7), (4, 624.7), (5, 650.6))]


class ParseScheduleTests(unittest.TestCase):
    def test_basic_lessons_with_rooms(self):
        words = HEADER + NUMBERS + [
            w(253.3, 576.7, "Ф-ра"),
            w(253.3, 600.7, "Физ"), w(275.1, 600.7, "307"),
            w(314.5, 600.7, "Общ"),  # соседняя колонка 10А, не должна попасть
            w(253.3, 624.7, "Кл.ч."), w(282.8, 624.7, "302"),
        ]
        result = parse([FakePage(words)])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["date"], "2026-12-01")
        self.assertEqual(result[0]["weekday"], "Вторник")
        lessons = result[0]["lessons"]
        self.assertEqual([(l["number"], l["subject"], l["room"]) for l in lessons],
                         [(2, "Ф-ра", None), (3, "Физ", "307"), (4, "Кл.ч.", "302")])
        self.assertEqual((lessons[0]["start"], lessons[0]["end"]), ("09:35", "10:15"))

    def test_subgroups_in_one_cell_become_one_lesson(self):
        words = HEADER + NUMBERS + [
            w(253.3, 596.0, "Иняз"), w(278.0, 596.0, "310"),
            w(253.3, 606.0, "Иняз"), w(278.0, 606.0, "309"),
        ]
        lessons = parse([FakePage(words)])[0]["lessons"]
        self.assertEqual(len(lessons), 1)
        self.assertEqual(lessons[0]["number"], 3)
        self.assertEqual(lessons[0]["subject"], "Иняз")
        self.assertEqual(lessons[0]["room"], "310/309")

    def test_stray_text_far_from_any_number_fails(self):
        words = HEADER + NUMBERS + [w(253.3, 576.7, "Ф-ра"), w(253.3, 800.0, "примечание")]
        with self.assertRaises(RuntimeError):
            parse([FakePage(words)])

    def test_weekday_mismatch_fails(self):
        words = HEADER + NUMBERS + [w(253.3, 576.7, "Ф-ра")]
        page = FakePage(words, "РАСПИСАНИЕ на 1 декабря 2026 уч.г. Среда")
        with self.assertRaises(RuntimeError):
            parse([page])

    def test_no_class_header_fails(self):
        words = [w(70.1, 524.1, "9А")] + NUMBERS
        with self.assertRaises(RuntimeError):
            parse([FakePage(words)])

    def test_no_lessons_for_class_fails(self):
        with self.assertRaises(RuntimeError):
            parse([FakePage(HEADER + NUMBERS)])


if __name__ == "__main__":
    unittest.main()
