"""Formatted report cards, class summaries, and TXT/HTML/CSV exporters."""

from __future__ import annotations

import csv
from datetime import datetime
import html
from pathlib import Path
from typing import List, Optional

from grade_system import GradeBook, Student


def format_student_report_card(book: GradeBook, student_id: str) -> str:
    """Format a printable plain-text performance report card for a student."""
    student = book.get_student(student_id)
    if student is None:
        raise KeyError(f"Student '{student_id}' not found.")

    rank = book.get_student_rank(student.student_id, class_section=student.class_section)
    section_count = len([s for s in book.list_students(class_section=student.class_section) if s.scores])
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")

    width = 72
    border = "=" * width
    dash = "-" * width

    lines: List[str] = [
        border,
        "STUDENT ACADEMIC PERFORMANCE REPORT CARD".center(width),
        border,
        f"Student ID : {student.student_id:<22} Section  : {student.class_section}",
        f"Name       : {student.name:<22} Email    : {student.email or '-'}",
        f"Generated  : {generated:<22} Class Rank: "
        + (f"{rank} of {section_count}" if rank is not None else "N/A"),
        dash,
        f"{'Subject':<24} {'Marks':>8} {'Max':>8} {'Percent':>9} {'Grade':>7} {'GP':>6}",
        dash,
    ]

    if not student.scores:
        lines.append("  No subject scores recorded yet.")
    else:
        for subj in sorted(student.scores.values(), key=lambda s: s.subject.casefold()):
            lines.append(
                f"{subj.subject:<24} {subj.score:>8.1f} {subj.max_score:>8.1f} "
                f"{subj.percentage:>8.1f}% {subj.letter_grade:>7} {subj.grade_point:>6.2f}"
            )

    status = "PASS" if student.passed else ("NO SCORES" if not student.scores else "FAIL (NEEDS IMPROVEMENT)")
    lines.extend(
        [
            dash,
            f"Total Marks    : {student.total_marks:.1f} / {student.total_max_marks:.1f}",
            f"Overall %      : {student.percentage:.2f}%    | Letter Grade : {student.letter_grade}",
            f"GPA (4.0)      : {student.gpa:.2f} / 4.00 | GPA %        : {student.gpa_percentage:.2f}%",
            f"Result Status  : {status}",
            border,
        ]
    )
    return "\n".join(lines)


def format_class_summary(book: GradeBook, class_section: Optional[str] = None) -> str:
    """Format a class-wide performance table and aggregate statistics report."""
    label = class_section if (class_section and class_section.casefold() != "all") else "All Sections"
    students = book.list_students(class_section=class_section, sort_by="percentage", reverse=True)
    stats = book.compute_class_statistics(class_section=class_section)

    width = 82
    border = "=" * width
    dash = "-" * width
    lines: List[str] = [
        border,
        f"CLASS PERFORMANCE SUMMARY ({label})".center(width),
        border,
        f"{'Rank':<5} {'ID':<8} {'Name':<20} {'Section':<12} {'Total':>11} {'Pct':>7} {'Grd':>4} {'GPA':>5} {'GPA%':>6}",
        dash,
    ]

    if not students:
        lines.append("  No students registered.")
    else:
        rank = 1
        for s in students:
            rank_str = str(rank) if s.scores else "-"
            if s.scores:
                rank += 1
            total_str = f"{s.total_marks:.0f}/{s.total_max_marks:.0f}" if s.scores else "-"
            lines.append(
                f"{rank_str:<5} {s.student_id:<8} {s.name[:20]:<20} {s.class_section[:12]:<12} "
                f"{total_str:>11} {s.percentage:>6.1f}% {s.letter_grade:>4} "
                f"{s.gpa:>5.2f} {s.gpa_percentage:>5.1f}%"
            )

    lines.extend(
        [
            dash,
            f"Students: {stats.student_count} (Graded: {stats.graded_student_count}) | "
            f"Pass Rate: {stats.pass_rate:.1f}% ({stats.pass_count}/{stats.graded_student_count})",
            f"Class Avg: {stats.average_percentage:.2f}% | Median: {stats.median_percentage:.2f}% | "
            f"High: {stats.highest_percentage:.2f}% | Low: {stats.lowest_percentage:.2f}%",
            f"Class Avg GPA: {stats.average_gpa:.2f} / 4.00 ({stats.average_gpa_percentage:.2f}%)",
        ]
    )
    if stats.top_performer:
        tid, tname, tpct = stats.top_performer
        lines.append(f"Top Performer: {tname} ({tid}) — {tpct:.2f}%")
    if stats.grade_distribution:
        dist_str = ", ".join(f"{g}: {c}" for g, c in stats.grade_distribution.items())
        lines.append(f"Grade Distribution: {dist_str}")
    if stats.subject_averages:
        lines.append("\nSubject-Wise Averages:")
        for subj, metrics in stats.subject_averages.items():
            lines.append(
                f"  - {subj:<22} Avg: {metrics['avg']:>6.2f}% | "
                f"High: {metrics['max']:>6.2f}% | Low: {metrics['min']:>6.2f}% (n={int(metrics['count'])})"
            )
    lines.append(border)
    return "\n".join(lines)


def export_report_card_txt(book: GradeBook, student_id: str, output_path: Optional[str | Path] = None) -> Path:
    student = book.get_student(student_id)
    if student is None:
        raise KeyError(f"Student '{student_id}' not found.")

    if output_path is None:
        reports_dir = book.file_path.parent / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        path = reports_dir / f"report_card_{student.student_id}.txt"
    else:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

    content = format_student_report_card(book, student.student_id)
    path.write_text(content + "\n", encoding="utf-8")
    return path


def export_report_card_html(book: GradeBook, student_id: str, output_path: Optional[str | Path] = None) -> Path:
    student = book.get_student(student_id)
    if student is None:
        raise KeyError(f"Student '{student_id}' not found.")

    if output_path is None:
        reports_dir = book.file_path.parent / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        path = reports_dir / f"report_card_{student.student_id}.html"
    else:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

    rank = book.get_student_rank(student.student_id, class_section=student.class_section)
    section_count = len([s for s in book.list_students(class_section=student.class_section) if s.scores])
    rank_str = f"{rank} of {section_count}" if rank is not None else "N/A"
    status = "PASS" if student.passed else ("NO SCORES" if not student.scores else "FAIL")
    status_color = "#15803d" if student.passed else "#b91c1c"

    rows_html = []
    for subj in sorted(student.scores.values(), key=lambda s: s.subject.casefold()):
        rows_html.append(
            "<tr>"
            f"<td>{html.escape(subj.subject)}</td>"
            f"<td>{subj.score:.1f}</td>"
            f"<td>{subj.max_score:.1f}</td>"
            f"<td>{subj.percentage:.1f}%</td>"
            f"<td><strong>{html.escape(subj.letter_grade)}</strong></td>"
            f"<td>{subj.grade_point:.2f}</td>"
            "</tr>"
        )
    table_body = "\n".join(rows_html) if rows_html else '<tr><td colspan="6">No scores recorded.</td></tr>'

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Report Card - {html.escape(student.name)}</title>
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 32px; color: #1e293b; }}
    .card {{ max-width: 760px; margin: auto; border: 2px solid #1e293b; padding: 24px; border-radius: 6px; }}
    h1 {{ margin: 0 0 16px; text-align: center; font-size: 22px; letter-spacing: 0.5px; }}
    .meta {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px 18px; margin-bottom: 18px; font-size: 14px; }}
    table {{ width: 100%; border-collapse: collapse; margin-bottom: 18px; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; font-size: 14px; }}
    th {{ background: #f1f5f9; }}
    .summary {{ background: #f8fafc; border: 1px solid #cbd5e1; padding: 12px 16px; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; font-size: 14px; }}
    .status {{ font-weight: bold; color: {status_color}; }}
    @media print {{ body {{ margin: 0; }} .card {{ border: 1px solid #000; }} }}
  </style>
</head>
<body>
  <div class="card">
    <h1>STUDENT ACADEMIC REPORT CARD</h1>
    <div class="meta">
      <div><strong>Student ID:</strong> {html.escape(student.student_id)}</div>
      <div><strong>Section:</strong> {html.escape(student.class_section)}</div>
      <div><strong>Name:</strong> {html.escape(student.name)}</div>
      <div><strong>Email:</strong> {html.escape(student.email or '-')}</div>
      <div><strong>Class Rank:</strong> {html.escape(rank_str)}</div>
      <div><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
    </div>
    <table>
      <thead>
        <tr><th>Subject</th><th>Marks</th><th>Max</th><th>Percentage</th><th>Grade</th><th>Grade Point</th></tr>
      </thead>
      <tbody>
        {table_body}
      </tbody>
    </table>
    <div class="summary">
      <div><strong>Total Marks:</strong> {student.total_marks:.1f} / {student.total_max_marks:.1f}</div>
      <div><strong>Overall Percentage:</strong> {student.percentage:.2f}% ({html.escape(student.letter_grade)})</div>
      <div><strong>GPA (4.0 Scale):</strong> {student.gpa:.2f} / 4.00</div>
      <div><strong>GPA Percentage:</strong> {student.gpa_percentage:.2f}%</div>
      <div><strong>Result Status:</strong> <span class="status">{status}</span></div>
    </div>
  </div>
</body>
</html>
"""
    path.write_text(doc, encoding="utf-8")
    return path


def export_class_csv(
    book: GradeBook,
    output_path: Optional[str | Path] = None,
    class_section: Optional[str] = None,
) -> Path:
    if output_path is None:
        reports_dir = book.file_path.parent / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        path = reports_dir / "class_summary.csv"
    else:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

    students = book.list_students(class_section=class_section, sort_by="percentage", reverse=True)
    all_subjects = sorted({subj for s in students for subj in s.scores.keys()}, key=str.casefold)

    header = ["Student ID", "Name", "Section", "Email"] + all_subjects + [
        "Total Marks",
        "Max Marks",
        "Percentage",
        "Letter Grade",
        "GPA",
        "GPA %",
        "Passed",
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        for s in students:
            subj_cells = [
                f"{s.scores[subj].score:.1f}" if subj in s.scores else ""
                for subj in all_subjects
            ]
            writer.writerow(
                [
                    s.student_id,
                    s.name,
                    s.class_section,
                    s.email,
                    *subj_cells,
                    f"{s.total_marks:.1f}",
                    f"{s.total_max_marks:.1f}",
                    f"{s.percentage:.2f}",
                    s.letter_grade,
                    f"{s.gpa:.2f}",
                    f"{s.gpa_percentage:.2f}",
                    "Yes" if s.passed else "No",
                ]
            )
    return path
