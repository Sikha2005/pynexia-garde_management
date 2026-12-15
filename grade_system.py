"""Core Student Grade Management engine, GPA calculations, class statistics, and JSON persistence."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import statistics
import tempfile
from typing import Any, Dict, Iterable, List, Optional, Tuple


GRADE_SCALE: Tuple[Tuple[float, str, float], ...] = (
    (90.0, "A+", 4.0),
    (85.0, "A", 4.0),
    (80.0, "A-", 3.7),
    (75.0, "B+", 3.3),
    (70.0, "B", 3.0),
    (65.0, "B-", 2.7),
    (60.0, "C+", 2.3),
    (55.0, "C", 2.0),
    (50.0, "C-", 1.7),
    (40.0, "D", 1.0),
    (0.0, "F", 0.0),
)

PASS_THRESHOLD_PERCENT = 40.0


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def score_to_grade(percentage: float) -> Tuple[str, float]:
    """Map a percentage score (0-100) to (letter_grade, 4.0-scale grade_point)."""
    for threshold, letter, gp in GRADE_SCALE:
        if percentage >= threshold:
            return letter, gp
    return "F", 0.0


@dataclass
class SubjectScore:
    """Academic score entry for a single subject."""

    subject: str
    score: float
    max_score: float = 100.0

    def __post_init__(self) -> None:
        self.subject = self.subject.strip()
        if not self.subject:
            raise ValueError("Subject name cannot be empty.")
        self.score = float(self.score)
        self.max_score = float(self.max_score)
        if self.max_score <= 0:
            raise ValueError("Maximum score must be positive.")
        if not (0.0 <= self.score <= self.max_score):
            raise ValueError(f"Score ({self.score}) must be between 0 and {self.max_score}.")

    @property
    def percentage(self) -> float:
        return (self.score / self.max_score) * 100.0

    @property
    def letter_grade(self) -> str:
        return score_to_grade(self.percentage)[0]

    @property
    def grade_point(self) -> float:
        return score_to_grade(self.percentage)[1]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "subject": self.subject,
            "score": self.score,
            "max_score": self.max_score,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SubjectScore":
        return cls(
            subject=str(data["subject"]),
            score=float(data["score"]),
            max_score=float(data.get("max_score", 100.0)),
        )


@dataclass
class Student:
    """Student profile and multi-subject academic performance."""

    student_id: str
    name: str
    class_section: str = "General"
    email: str = ""
    scores: Dict[str, SubjectScore] = field(default_factory=dict)
    updated_at: str = ""

    @property
    def total_marks(self) -> float:
        return sum(item.score for item in self.scores.values())

    @property
    def total_max_marks(self) -> float:
        return sum(item.max_score for item in self.scores.values())

    @property
    def percentage(self) -> float:
        if self.total_max_marks <= 0:
            return 0.0
        return (self.total_marks / self.total_max_marks) * 100.0

    @property
    def letter_grade(self) -> str:
        if not self.scores:
            return "N/A"
        return score_to_grade(self.percentage)[0]

    @property
    def gpa(self) -> float:
        if not self.scores:
            return 0.0
        return sum(item.grade_point for item in self.scores.values()) / len(self.scores)

    @property
    def gpa_percentage(self) -> float:
        """Convert 4.0-scale GPA to percentage (0-100%)."""
        return (self.gpa / 4.0) * 100.0

    @property
    def passed(self) -> bool:
        if not self.scores:
            return False
        return all(item.percentage >= PASS_THRESHOLD_PERCENT for item in self.scores.values())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "student_id": self.student_id,
            "name": self.name,
            "class_section": self.class_section,
            "email": self.email,
            "updated_at": self.updated_at,
            "scores": [item.to_dict() for item in sorted(self.scores.values(), key=lambda s: s.subject.casefold())],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Student":
        raw_scores = data.get("scores", [])
        score_map: Dict[str, SubjectScore] = {}
        if isinstance(raw_scores, dict):
            iterable: Iterable[Dict[str, Any]] = raw_scores.values()
        else:
            iterable = raw_scores
        for item in iterable:
            entry = SubjectScore.from_dict(item)
            score_map[entry.subject] = entry

        return cls(
            student_id=str(data["student_id"]),
            name=str(data["name"]),
            class_section=str(data.get("class_section", "General")) or "General",
            email=str(data.get("email", "")),
            scores=score_map,
            updated_at=str(data.get("updated_at", "")),
        )


@dataclass(frozen=True)
class ClassStatistics:
    """Aggregate academic statistics across a class or section."""

    student_count: int
    graded_student_count: int
    average_percentage: float
    median_percentage: float
    highest_percentage: float
    lowest_percentage: float
    average_gpa: float
    average_gpa_percentage: float
    pass_count: int
    pass_rate: float
    top_performer: Optional[Tuple[str, str, float]]
    grade_distribution: Dict[str, int]
    subject_averages: Dict[str, Dict[str, float]]


class GradeBook:
    """Manages student profiles, subject marks, analytics, and JSON file persistence."""

    def __init__(self, file_path: Optional[str | Path] = None) -> None:
        default_path = Path(__file__).resolve().parent / "grades.json"
        self.file_path: Path = Path(file_path) if file_path is not None else default_path
        self.students: Dict[str, Student] = {}

        if self.file_path.exists():
            self.load()
        else:
            self.save()

    def load(self) -> None:
        with self.file_path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)

        raw_students = payload.get("students", {})
        items = raw_students.values() if isinstance(raw_students, dict) else raw_students
        self.students = {}
        for item in items:
            student = Student.from_dict(item)
            self.students[student.student_id] = student

    def save(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "updated_at": _utc_now_iso(),
            "students": {
                sid: self.students[sid].to_dict()
                for sid in sorted(self.students, key=lambda k: k.casefold())
            },
        }
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{self.file_path.stem}_",
            suffix=".tmp",
            dir=str(self.file_path.parent),
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                json.dump(payload, tmp_file, indent=2, ensure_ascii=False)
                tmp_file.write("\n")
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_name, self.file_path)
        except Exception:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)
            raise

    def __len__(self) -> int:
        return len(self.students)

    # --- Student Profile CRUD ---

    def add_student(
        self,
        student_id: str,
        name: str,
        class_section: str = "General",
        email: str = "",
        initial_scores: Optional[Dict[str, float]] = None,
    ) -> Student:
        sid = (student_id or "").strip()
        clean_name = (name or "").strip()
        if not sid:
            raise ValueError("Student ID cannot be empty.")
        if not clean_name:
            raise ValueError("Student name cannot be empty.")
        if any(existing_id.casefold() == sid.casefold() for existing_id in self.students):
            raise ValueError(f"Student ID '{sid}' already exists.")

        scores: Dict[str, SubjectScore] = {}
        if initial_scores:
            for subj, val in initial_scores.items():
                entry = SubjectScore(subject=subj, score=val)
                scores[entry.subject] = entry

        student = Student(
            student_id=sid,
            name=clean_name,
            class_section=(class_section or "").strip() or "General",
            email=(email or "").strip(),
            scores=scores,
            updated_at=_utc_now_iso(),
        )
        self.students[sid] = student
        self.save()
        return student

    def get_student(self, student_id: str) -> Optional[Student]:
        sid = (student_id or "").strip()
        if sid in self.students:
            return self.students[sid]
        for key, student in self.students.items():
            if key.casefold() == sid.casefold():
                return student
        return None

    def update_student(
        self,
        student_id: str,
        *,
        name: Optional[str] = None,
        class_section: Optional[str] = None,
        email: Optional[str] = None,
    ) -> Student:
        student = self.get_student(student_id)
        if student is None:
            raise KeyError(f"Student '{student_id}' not found.")

        if name is not None:
            clean_name = name.strip()
            if not clean_name:
                raise ValueError("Student name cannot be empty.")
            student.name = clean_name
        if class_section is not None:
            student.class_section = class_section.strip() or "General"
        if email is not None:
            student.email = email.strip()

        student.updated_at = _utc_now_iso()
        self.save()
        return student

    def delete_student(self, student_id: str) -> Student:
        student = self.get_student(student_id)
        if student is None:
            raise KeyError(f"Student '{student_id}' not found.")
        del self.students[student.student_id]
        self.save()
        return student

    # --- Subject Score CRUD ---

    def _find_subject_key(self, student: Student, subject: str) -> Optional[str]:
        target = subject.strip().casefold()
        for existing in student.scores:
            if existing.casefold() == target:
                return existing
        return None

    def set_score(
        self,
        student_id: str,
        subject: str,
        score: float,
        max_score: float = 100.0,
    ) -> SubjectScore:
        """Add or update a subject score for a student."""
        student = self.get_student(student_id)
        if student is None:
            raise KeyError(f"Student '{student_id}' not found.")

        entry = SubjectScore(subject=subject, score=score, max_score=max_score)
        existing_key = self._find_subject_key(student, entry.subject)
        if existing_key is not None and existing_key != entry.subject:
            del student.scores[existing_key]
        student.scores[entry.subject] = entry
        student.updated_at = _utc_now_iso()
        self.save()
        return entry

    def delete_score(self, student_id: str, subject: str) -> SubjectScore:
        """Delete a subject score entry from a student's profile."""
        student = self.get_student(student_id)
        if student is None:
            raise KeyError(f"Student '{student_id}' not found.")

        existing_key = self._find_subject_key(student, subject)
        if existing_key is None:
            raise KeyError(f"Subject '{subject}' not found for student '{student.student_id}'.")

        removed = student.scores.pop(existing_key)
        student.updated_at = _utc_now_iso()
        self.save()
        return removed

    # --- Querying & Sorting ---

    def list_students(
        self,
        class_section: Optional[str] = None,
        sort_by: str = "name",
        reverse: bool = False,
    ) -> List[Student]:
        results = list(self.students.values())
        if class_section and class_section.casefold() != "all":
            sec_cf = class_section.strip().casefold()
            results = [s for s in results if s.class_section.casefold() == sec_cf]

        key_map = {
            "name": lambda s: (s.name.casefold(), s.student_id.casefold()),
            "id": lambda s: s.student_id.casefold(),
            "percentage": lambda s: (s.percentage, s.name.casefold()),
            "gpa": lambda s: (s.gpa, s.percentage, s.name.casefold()),
        }
        key_fn = key_map.get(sort_by, key_map["name"])
        results.sort(key=key_fn, reverse=reverse)
        return results

    def search_students(self, query: str, class_section: Optional[str] = None) -> List[Student]:
        candidates = self.list_students(class_section=class_section)
        q = (query or "").strip().casefold()
        if not q:
            return candidates
        return [
            s
            for s in candidates
            if q in s.student_id.casefold()
            or q in s.name.casefold()
            or q in s.class_section.casefold()
            or q in s.email.casefold()
        ]

    def list_sections(self) -> List[str]:
        return sorted({s.class_section for s in self.students.values()}, key=str.casefold)

    def get_student_rank(self, student_id: str, class_section: Optional[str] = None) -> Optional[int]:
        student = self.get_student(student_id)
        if student is None or not student.scores:
            return None
        graded = [
            s for s in self.list_students(class_section=class_section) if s.scores
        ]
        graded.sort(key=lambda s: (-s.percentage, -s.gpa, s.name.casefold()))
        for idx, item in enumerate(graded, start=1):
            if item.student_id == student.student_id:
                return idx
        return None

    # --- Class-Wide Statistics ---

    def compute_class_statistics(self, class_section: Optional[str] = None) -> ClassStatistics:
        students = self.list_students(class_section=class_section)
        graded = [s for s in students if s.scores]

        grade_dist: Dict[str, int] = {letter: 0 for _, letter, _ in GRADE_SCALE}
        if not graded:
            return ClassStatistics(
                student_count=len(students),
                graded_student_count=0,
                average_percentage=0.0,
                median_percentage=0.0,
                highest_percentage=0.0,
                lowest_percentage=0.0,
                average_gpa=0.0,
                average_gpa_percentage=0.0,
                pass_count=0,
                pass_rate=0.0,
                top_performer=None,
                grade_distribution=grade_dist,
                subject_averages={},
            )

        percentages = [s.percentage for s in graded]
        gpas = [s.gpa for s in graded]
        pass_count = sum(1 for s in graded if s.passed)

        for s in graded:
            grade_dist[s.letter_grade] = grade_dist.get(s.letter_grade, 0) + 1

        top = max(graded, key=lambda s: (s.percentage, s.gpa))

        # Subject-wise aggregate metrics (case-insensitive grouping)
        subject_buckets: Dict[str, List[float]] = {}
        display_names: Dict[str, str] = {}
        for s in graded:
            for subj_name, entry in s.scores.items():
                key = subj_name.casefold()
                display_names.setdefault(key, subj_name)
                subject_buckets.setdefault(key, []).append(entry.percentage)

        subject_averages: Dict[str, Dict[str, float]] = {}
        for key in sorted(subject_buckets, key=lambda k: display_names[k].casefold()):
            vals = subject_buckets[key]
            subject_averages[display_names[key]] = {
                "avg": round(sum(vals) / len(vals), 2),
                "max": round(max(vals), 2),
                "min": round(min(vals), 2),
                "count": float(len(vals)),
            }

        avg_gpa = sum(gpas) / len(gpas)
        return ClassStatistics(
            student_count=len(students),
            graded_student_count=len(graded),
            average_percentage=round(sum(percentages) / len(percentages), 2),
            median_percentage=round(statistics.median(percentages), 2),
            highest_percentage=round(max(percentages), 2),
            lowest_percentage=round(min(percentages), 2),
            average_gpa=round(avg_gpa, 2),
            average_gpa_percentage=round((avg_gpa / 4.0) * 100.0, 2),
            pass_count=pass_count,
            pass_rate=round((pass_count / len(graded)) * 100.0, 2),
            top_performer=(top.student_id, top.name, round(top.percentage, 2)),
            grade_distribution={k: v for k, v in grade_dist.items() if v > 0},
            subject_averages=subject_averages,
        )

    def load_demo_data(self) -> int:
        """Populate sample students for quick exploration without overwriting existing IDs."""
        demo_students = [
            ("S101", "Alice Johnson", "Grade 10-A", "alice@school.edu", {"Mathematics": 94, "Physics": 89, "Chemistry": 91, "English": 88, "Computer Science": 96}),
            ("S102", "Brian Smith", "Grade 10-A", "brian@school.edu", {"Mathematics": 78, "Physics": 74, "Chemistry": 81, "English": 85, "Computer Science": 82}),
            ("S103", "Clara Davis", "Grade 10-A", "clara@school.edu", {"Mathematics": 62, "Physics": 58, "Chemistry": 65, "English": 72, "Computer Science": 69}),
            ("S104", "David Lee", "Grade 10-B", "david@school.edu", {"Mathematics": 88, "Physics": 92, "Chemistry": 84, "English": 79, "Computer Science": 90}),
            ("S105", "Elena Martinez", "Grade 10-B", "elena@school.edu", {"Mathematics": 45, "Physics": 36, "Chemistry": 48, "English": 61, "Computer Science": 52}),
        ]
        added = 0
        for sid, name, sec, email, scores in demo_students:
            if self.get_student(sid) is None:
                self.add_student(sid, name, sec, email, scores)
                added += 1
        return added
