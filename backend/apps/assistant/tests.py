from datetime import date
from django.test import SimpleTestCase
from .views import normalize, period


class BusinessNLUDateTests(SimpleTestCase):
    today = date(2026, 12, 19)

    def test_last_month(self):
        self.assertEqual(period('revenue last month', self.today), (date(2026,11,1),date(2026,12,1)))

    def test_week(self):
        self.assertEqual(period('classes this week', self.today), (date(2026,12,14),date(2026,12,21)))

    def test_date(self):
        self.assertEqual(period('classes 2026-12-19', self.today), (self.today,date(2026,12,20)))

    def test_legacy_student_number(self):
        self.assertIsNone(period('balance stu-0001', self.today))

    def test_invalid_or_multiple_periods(self):
        for q in ['2026-02-30', 'today and tomorrow', 'last year']:
            with self.subTest(q=q), self.assertRaises(ValueError):
                period(q, self.today)

    def test_normalization(self):
        self.assertEqual(normalize('How many learners?'), 'how many students?')
