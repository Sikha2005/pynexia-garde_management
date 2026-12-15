"""Interactive Terminal Administrator CLI for Student Grade Management."""

from __future__ import annotations

from typing import Optional

from grade_system import GradeBook
from report_generator import (
    export_class_csv,
    export_report_card_html,
    export_report_card_txt,
    format_class_summary,
    format_student_report_card,
)


def _prompt_student_id(book: GradeBook, prompt: str = "Enter Student ID: ") -> Optional[str]:
    sid = input(prompt).strip()
    if not sid:
        return None
    student = book.get_student(sid)
    if student is None:
        print(f"Student ID '{sid}' not found.")
        return None
    return student.student_id


def _handle_add_student(book: GradeBook) -> None:
    print("\n--- Add Student Profile ---")
    sid = input("Student ID (e.g. S101): ").strip()
    name = input("Full Name: ").strip()
    section = input("Class / Section [General]: ").strip() or "General"
    email = input("Email (optional): ").strip()
    try:
        student = book.add_student(sid, name, section, email)
        print(f"Added student '{student.name}' (ID: {student.student_id}).")
    except ValueError as exc:
        print(f"Error: {exc}")


def _handle_update_student(book: GradeBook) -> None:
    print("\n--- Update Student Profile ---")
    sid = _prompt_student_id(book)
    if sid is None:
        return
    student = book.get_student(sid)
    assert student is not None

    name = input(f"Name [{student.name}]: ").strip()
    section = input(f"Section [{student.class_section}]: ").strip()
    email = input(f"Email [{student.email or '-'}] ('-' to clear): ").strip()
    try:
        updated = book.update_student(
            sid,
            name=name if name else None,
            class_section=section if section else None,
            email="" if email == "-" else (email if email else None),
        )
        print(f"Updated profile for '{updated.name}' ({updated.student_id}).")
    except (ValueError, KeyError) as exc:
        print(f"Error: {exc}")


def _handle_delete_student(book: GradeBook) -> None:
    print("\n--- Delete Student Profile ---")
    sid = _prompt_student_id(book)
    if sid is None:
        return
    student = book.get_student(sid)
    assert student is not None
    confirm = input(f"Delete '{student.name}' ({student.student_id}) and all scores? (y/N): ").strip().lower()
    if confirm in ("y", "yes"):
        book.delete_student(sid)
        print(f"Deleted student '{student.name}'.")
    else:
        print("Cancelled.")


def _handle_set_score(book: GradeBook) -> None:
    print("\n--- Add / Update Subject Score ---")
    sid = _prompt_student_id(book)
    if sid is None:
        return
    subject = input("Subject Name (e.g. Mathematics): ").strip()
    score_raw = input("Score Obtained: ").strip()
    max_raw = input("Max Score [100]: ").strip() or "100"
    try:
        entry = book.set_score(sid, subject, float(score_raw), float(max_raw))
        print(
            f"Saved {entry.subject}: {entry.score:.1f}/{entry.max_score:.1f} "
            f"({entry.percentage:.1f}%, Grade {entry.letter_grade})."
        )
    except (ValueError, KeyError) as exc:
        print(f"Error: {exc}")


def _handle_delete_score(book: GradeBook) -> None:
    print("\n--- Delete Subject Score ---")
    sid = _prompt_student_id(book)
    if sid is None:
        return
    student = book.get_student(sid)
    assert student is not None
    if not student.scores:
        print("This student has no recorded scores.")
        return
    print("Recorded subjects:", ", ".join(sorted(student.scores.keys())))
    subject = input("Subject Name to delete: ").strip()
    try:
        removed = book.delete_score(sid, subject)
        print(f"Deleted score for '{removed.subject}' from {student.name}.")
    except KeyError as exc:
        print(f"Error: {exc}")


def _handle_report_card(book: GradeBook) -> None:
    print("\n--- Student Performance Report Card ---")
    sid = _prompt_student_id(book)
    if sid is None:
        return
    print()
    print(format_student_report_card(book, sid))
    export_choice = input("\nExport report card? (txt / html / both / enter to skip): ").strip().lower()
    if export_choice in ("txt", "both"):
        p = export_report_card_txt(book, sid)
        print(f"Saved TXT report card: {p}")
    if export_choice in ("html", "both"):
        p = export_report_card_html(book, sid)
        print(f"Saved HTML report card: {p}")


def _handle_class_summary(book: GradeBook) -> None:
    sections = book.list_sections()
    section: Optional[str] = None
    if sections:
        print(f"Available sections: {', '.join(sections)}")
        raw = input("Filter by section (blank for All): ").strip()
        if raw:
            section = raw
    print()
    print(format_class_summary(book, class_section=section))
    if input("Export class summary to CSV? (y/N): ").strip().lower() in ("y", "yes"):
        p = export_class_csv(book, class_section=section)
        print(f"Saved CSV summary: {p}")


def run_terminal_cli(file_path: Optional[str] = None, load_demo: bool = False) -> None:
    """Run the interactive administrator CLI."""
    book = GradeBook(file_path=file_path)
    if load_demo:
        added = book.load_demo_data()
        print(f"Loaded {added} demo student(s).")

    print(f"=== Student Grade Management System === (Storage: {book.file_path})")
    while True:
        print(
            f"\n[{len(book)} student(s)] Administrator Menu:\n"
            "  1. View Class Summary & Statistics\n"
            "  2. Add Student Profile\n"
            "  3. Update Student Profile\n"
            "  4. Delete Student Profile\n"
            "  5. Add / Update Subject Score\n"
            "  6. Delete Subject Score\n"
            "  7. View / Export Student Report Card\n"
            "  8. Load Demo Class Data\n"
            "  9. Exit"
        )
        choice = input("Selection (1-9): ").strip()

        if choice == "1":
            _handle_class_summary(book)
        elif choice == "2":
            _handle_add_student(book)
        elif choice == "3":
            _handle_update_student(book)
        elif choice == "4":
            _handle_delete_student(book)
        elif choice == "5":
            _handle_set_score(book)
        elif choice == "6":
            _handle_delete_score(book)
        elif choice == "7":
            _handle_report_card(book)
        elif choice == "8":
            added = book.load_demo_data()
            print(f"Added {added} demo student(s).")
        elif choice in ("9", "q", "quit", "exit"):
            print("All grade data saved. Goodbye!")
            break
        else:
            print("Invalid option. Please choose 1-9.")
