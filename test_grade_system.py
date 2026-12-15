"""Unit tests for Student Grade Management System CRUD, GPA, statistics, and report exports."""

import csv
from pathlib import Path
import tempfile
import unittest

from grade_system import GradeBook, score_to_grade
from report_generator import (
    export_class_csv,
    export_report_card_html,
    export_report_card_txt,
    format_class_summary,
    format_student_report_card,
)


class TestGradeManagement(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "grades.json"
        self.book = GradeBook(file_path=self.db_path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_grade_scale_mapping(self):
        self.assertEqual(score_to_grade(95.0), ("A+", 4.0))
        self.assertEqual(score_to_grade(82.0), ("A-", 3.7))
        self.assertEqual(score_to_grade(71.0), ("B", 3.0))
        self.assertEqual(score_to_grade(45.0), ("D", 1.0))
        self.assertEqual(score_to_grade(35.0), ("F", 0.0))

    def test_student_and_score_crud_persistence(self):
        alice = self.book.add_student("S101", "Alice", "10-A", "alice@school.edu")
        self.book.set_score("S101", "Math", 90)
        self.book.set_score("S101", "Physics", 80)

        # Case-insensitive subject update overwrites existing "Math" rather than duplicating
        self.book.set_score("S101", "math", 95)
        self.assertEqual(len(alice.scores), 2)
        self.assertEqual(alice.total_marks, 175.0)
        self.assertAlmostEqual(alice.percentage, 87.5)
        self.assertEqual(alice.letter_grade, "A")
        self.assertAlmostEqual(alice.gpa, 3.85)
        self.assertAlmostEqual(alice.gpa_percentage, 96.25)

        # Update profile and delete a subject
        self.book.update_student("S101", name="Alice Johnson")
        self.book.delete_score("S101", "physics")
        self.assertEqual(len(alice.scores), 1)

        # Reload from JSON and verify persistence
        reloaded = GradeBook(file_path=self.db_path)
        loaded_alice = reloaded.get_student("s101")
        self.assertIsNotNone(loaded_alice)
        self.assertEqual(loaded_alice.name, "Alice Johnson")
        self.assertEqual(loaded_alice.total_marks, 95.0)

        # Delete student
        reloaded.delete_student("S101")
        self.assertEqual(len(reloaded), 0)

    def test_validation_errors(self):
        self.book.add_student("S1", "Student One")
        with self.assertRaises(ValueError):
            self.book.add_student("s1", "Duplicate")
        with self.assertRaises(ValueError):
            self.book.set_score("S1", "Math", 105, max_score=100)
        with self.assertRaises(ValueError):
            self.book.set_score("S1", "Math", -5)
        with self.assertRaises(KeyError):
            self.book.delete_score("S1", "Nonexistent")

    def test_class_statistics_and_rank(self):
        self.book.add_student("S1", "Alice", "10-A", initial_scores={"Math": 92, "Science": 88})
        self.book.add_student("S2", "Bob", "10-A", initial_scores={"Math": 74, "Science": 76})
        self.book.add_student("S3", "Eve", "10-A", initial_scores={"Math": 35, "Science": 55})

        stats = self.book.compute_class_statistics("10-A")
        self.assertEqual(stats.student_count, 3)
        self.assertEqual(stats.graded_student_count, 3)
        self.assertEqual(stats.highest_percentage, 90.0)
        self.assertEqual(stats.lowest_percentage, 45.0)
        self.assertEqual(stats.median_percentage, 75.0)
        self.assertAlmostEqual(stats.average_percentage, 70.0)
        self.assertEqual(stats.pass_count, 2)  # Eve failed Math (35 < 40)
        self.assertEqual(stats.top_performer, ("S1", "Alice", 90.0))
        self.assertEqual(self.book.get_student_rank("S1", "10-A"), 1)
        self.assertEqual(self.book.get_student_rank("S2", "10-A"), 2)

    def test_report_cards_and_exports(self):
        self.book.load_demo_data()
        txt_card = format_student_report_card(self.book, "S101")
        self.assertIn("Alice Johnson", txt_card)
        self.assertIn("GPA (4.0)", txt_card)
        self.assertIn("PASS", txt_card)

        summary = format_class_summary(self.book)
        self.assertIn("CLASS PERFORMANCE SUMMARY", summary)
        self.assertIn("Subject-Wise Averages", summary)

        out_dir = Path(self._tmp.name) / "exports"
        txt_path = export_report_card_txt(self.book, "S101", out_dir / "s101.txt")
        html_path = export_report_card_html(self.book, "S101", out_dir / "s101.html")
        csv_path = export_class_csv(self.book, out_dir / "class.csv")

        self.assertTrue(txt_path.exists())
        self.assertIn("STUDENT ACADEMIC REPORT CARD", html_path.read_text(encoding="utf-8"))
        with csv_path.open("r", encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        self.assertEqual(len(rows), 6)  # Header + 5 demo students


if __name__ == "__main__":
    unittest.main()
