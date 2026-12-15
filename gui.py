"""Tkinter Administrator Dashboard GUI for the Student Grade Management System."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from grade_system import GradeBook
from report_generator import (
    export_class_csv,
    export_report_card_html,
    export_report_card_txt,
    format_class_summary,
    format_student_report_card,
)


class GradeManagementGUI:
    """Comprehensive GUI for managing student profiles, multi-subject scores, stats, and report cards."""

    def __init__(self, root: tk.Tk, file_path: Optional[str] = None, load_demo: bool = False) -> None:
        self.root = root
        self.root.title("Student Grade Management System")
        self.root.geometry("1120x660")
        self.root.minsize(980, 560)
        self.root.configure(bg="#f4f6f9")

        self.book = GradeBook(file_path=file_path)
        if load_demo:
            self.book.load_demo_data()

        self.selected_student_id: Optional[str] = None

        # Filter controls
        self.search_var = tk.StringVar()
        self.section_filter_var = tk.StringVar(value="All")
        self.sort_by_var = tk.StringVar(value="name")

        # Profile fields
        self.sid_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.section_var = tk.StringVar(value="Grade 10-A")
        self.email_var = tk.StringVar()

        # Subject score fields
        self.subject_var = tk.StringVar()
        self.score_var = tk.StringVar()
        self.max_score_var = tk.StringVar(value="100")

        self.student_summary_var = tk.StringVar(value="Select or add a student to manage marks.")
        self.status_var = tk.StringVar(value="")

        self._build_ui()
        self.search_var.trace_add("write", lambda *_: self.refresh_all())
        self.refresh_all()

    def _build_ui(self) -> None:
        # Top Toolbar
        toolbar = tk.Frame(self.root, bg="#1e293b", padx=14, pady=9)
        toolbar.pack(fill=tk.X)

        tk.Label(
            toolbar,
            text="Student Grade Management System",
            font=("Segoe UI", 14, "bold"),
            bg="#1e293b",
            fg="#ffffff",
        ).pack(side=tk.LEFT)

        ttk.Button(toolbar, text="Export Class CSV", command=self.export_csv).pack(side=tk.RIGHT, padx=4)
        ttk.Button(toolbar, text="Load Demo Class", command=self.load_demo).pack(side=tk.RIGHT, padx=4)

        # Split container
        main = tk.Frame(self.root, bg="#f4f6f9", padx=12, pady=10)
        main.pack(fill=tk.BOTH, expand=True)

        # Left Pane: Student Directory
        left = tk.Frame(main, bg="#f4f6f9", width=480)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))

        filter_row = tk.Frame(left, bg="#f4f6f9", pady=4)
        filter_row.pack(fill=tk.X)

        tk.Label(filter_row, text="Search:", bg="#f4f6f9", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        ttk.Entry(filter_row, textvariable=self.search_var, width=18).pack(side=tk.LEFT, padx=(4, 8), fill=tk.X, expand=True)

        tk.Label(filter_row, text="Section:", bg="#f4f6f9", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.section_combo = ttk.Combobox(filter_row, textvariable=self.section_filter_var, state="readonly", width=11)
        self.section_combo.pack(side=tk.LEFT, padx=(4, 8))
        self.section_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_all())

        tk.Label(filter_row, text="Sort:", bg="#f4f6f9", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        sort_combo = ttk.Combobox(
            filter_row,
            textvariable=self.sort_by_var,
            values=("name", "id", "percentage", "gpa"),
            state="readonly",
            width=10,
        )
        sort_combo.pack(side=tk.LEFT, padx=(4, 0))
        sort_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_all())

        tree_wrap = tk.Frame(left, bg="#ffffff", bd=1, relief=tk.SOLID)
        tree_wrap.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        cols = ("id", "name", "section", "total", "pct", "grade", "gpa", "gpapct")
        self.student_tree = ttk.Treeview(tree_wrap, columns=cols, show="headings", selectmode="browse")
        headers = {
            "id": ("ID", 62),
            "name": ("Name", 135),
            "section": ("Section", 82),
            "total": ("Total", 76),
            "pct": ("Pct %", 58),
            "grade": ("Grd", 40),
            "gpa": ("GPA", 46),
            "gpapct": ("GPA %", 56),
        }
        for key, (label, w) in headers.items():
            self.student_tree.heading(key, text=label)
            self.student_tree.column(key, width=w, anchor=tk.W if key in ("id", "name", "section") else tk.E)

        st_scroll = ttk.Scrollbar(tree_wrap, command=self.student_tree.yview)
        self.student_tree.configure(yscrollcommand=st_scroll.set)
        st_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.student_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.student_tree.bind("<<TreeviewSelect>>", self._on_student_select)

        # Right Pane: Notebook (Student & Scores | Report Card | Class Statistics)
        right = ttk.Notebook(main, width=560)
        right.pack(side=tk.RIGHT, fill=tk.BOTH)

        self._build_manage_tab(right)
        self._build_report_tab(right)
        self._build_stats_tab(right)

        # Status Bar
        tk.Label(
            self.root,
            textvariable=self.status_var,
            font=("Segoe UI", 8),
            bg="#e2e8f0",
            fg="#334155",
            anchor=tk.W,
            padx=12,
            pady=4,
        ).pack(side=tk.BOTTOM, fill=tk.X)

    def _build_manage_tab(self, notebook: ttk.Notebook) -> None:
        tab = tk.Frame(notebook, bg="#ffffff", padx=12, pady=10)
        notebook.add(tab, text="Student & Scores")

        # Profile Form
        prof = tk.LabelFrame(tab, text="Student Profile", bg="#ffffff", padx=10, pady=8, font=("Segoe UI", 9, "bold"))
        prof.pack(fill=tk.X, pady=(0, 10))
        prof.columnconfigure(1, weight=1)
        prof.columnconfigure(3, weight=1)

        tk.Label(prof, text="ID *:", bg="#ffffff").grid(row=0, column=0, sticky="w", padx=4, pady=3)
        ttk.Entry(prof, textvariable=self.sid_var, width=14).grid(row=0, column=1, sticky="ew", padx=4, pady=3)

        tk.Label(prof, text="Name *:", bg="#ffffff").grid(row=0, column=2, sticky="w", padx=4, pady=3)
        ttk.Entry(prof, textvariable=self.name_var, width=22).grid(row=0, column=3, sticky="ew", padx=4, pady=3)

        tk.Label(prof, text="Section:", bg="#ffffff").grid(row=1, column=0, sticky="w", padx=4, pady=3)
        ttk.Entry(prof, textvariable=self.section_var, width=14).grid(row=1, column=1, sticky="ew", padx=4, pady=3)

        tk.Label(prof, text="Email:", bg="#ffffff").grid(row=1, column=2, sticky="w", padx=4, pady=3)
        ttk.Entry(prof, textvariable=self.email_var, width=22).grid(row=1, column=3, sticky="ew", padx=4, pady=3)

        p_btns = tk.Frame(prof, bg="#ffffff")
        p_btns.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(6, 0))
        ttk.Button(p_btns, text="Add Student", command=self.add_student).pack(side=tk.LEFT, padx=(0, 6))
        self.upd_student_btn = ttk.Button(p_btns, text="Update Profile", command=self.update_student, state=tk.DISABLED)
        self.upd_student_btn.pack(side=tk.LEFT, padx=(0, 6))
        self.del_student_btn = ttk.Button(p_btns, text="Delete Student", command=self.delete_student, state=tk.DISABLED)
        self.del_student_btn.pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(p_btns, text="Clear", command=self.clear_profile_form).pack(side=tk.RIGHT)

        # Subject Scores Section
        scores_box = tk.LabelFrame(
            tab,
            text="Subject Marks (Click a row to edit)",
            bg="#ffffff",
            padx=10,
            pady=8,
            font=("Segoe UI", 9, "bold"),
        )
        scores_box.pack(fill=tk.BOTH, expand=True)

        sc_entry = tk.Frame(scores_box, bg="#ffffff")
        sc_entry.pack(fill=tk.X, pady=(0, 6))

        tk.Label(sc_entry, text="Subject:", bg="#ffffff").pack(side=tk.LEFT)
        ttk.Entry(sc_entry, textvariable=self.subject_var, width=18).pack(side=tk.LEFT, padx=(4, 8), fill=tk.X, expand=True)
        tk.Label(sc_entry, text="Score:", bg="#ffffff").pack(side=tk.LEFT)
        ttk.Entry(sc_entry, textvariable=self.score_var, width=7).pack(side=tk.LEFT, padx=(4, 8))
        tk.Label(sc_entry, text="Max:", bg="#ffffff").pack(side=tk.LEFT)
        ttk.Entry(sc_entry, textvariable=self.max_score_var, width=6).pack(side=tk.LEFT, padx=(4, 8))

        self.set_score_btn = ttk.Button(sc_entry, text="Save Score", command=self.save_score, state=tk.DISABLED)
        self.set_score_btn.pack(side=tk.LEFT, padx=(0, 4))
        self.del_score_btn = ttk.Button(sc_entry, text="Delete Score", command=self.delete_score, state=tk.DISABLED)
        self.del_score_btn.pack(side=tk.LEFT)

        s_wrap = tk.Frame(scores_box, bg="#ffffff")
        s_wrap.pack(fill=tk.BOTH, expand=True)

        sc_cols = ("subject", "score", "max", "pct", "grade", "gp")
        self.score_tree = ttk.Treeview(s_wrap, columns=sc_cols, show="headings", height=7, selectmode="browse")
        for key, label, w in (
            ("subject", "Subject", 180),
            ("score", "Marks", 70),
            ("max", "Max", 65),
            ("pct", "Percent", 75),
            ("grade", "Grade", 60),
            ("gp", "GP", 55),
        ):
            self.score_tree.heading(key, text=label)
            self.score_tree.column(key, width=w, anchor=tk.W if key == "subject" else tk.E)

        sc_scroll = ttk.Scrollbar(s_wrap, command=self.score_tree.yview)
        self.score_tree.configure(yscrollcommand=sc_scroll.set)
        sc_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.score_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.score_tree.bind("<<TreeviewSelect>>", self._on_score_select)

        tk.Label(
            tab,
            textvariable=self.student_summary_var,
            font=("Segoe UI", 9, "bold"),
            bg="#f1f5f9",
            fg="#0f172a",
            anchor=tk.W,
            padx=8,
            pady=6,
        ).pack(fill=tk.X, pady=(8, 0))

    def _build_report_tab(self, notebook: ttk.Notebook) -> None:
        tab = tk.Frame(notebook, bg="#ffffff", padx=12, pady=10)
        notebook.add(tab, text="Report Card")

        btns = tk.Frame(tab, bg="#ffffff", pady=4)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Export .TXT Report Card", command=self.export_txt_report).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btns, text="Export Printable .HTML", command=self.export_html_report).pack(side=tk.LEFT)

        self.report_text = tk.Text(tab, font=("Consolas", 9), wrap=tk.NONE, bg="#f8fafc", relief=tk.SOLID, bd=1)
        r_scroll = ttk.Scrollbar(tab, command=self.report_text.yview)
        self.report_text.configure(yscrollcommand=r_scroll.set)
        r_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.report_text.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

    def _build_stats_tab(self, notebook: ttk.Notebook) -> None:
        tab = tk.Frame(notebook, bg="#ffffff", padx=12, pady=10)
        notebook.add(tab, text="Class Statistics")

        self.stats_text = tk.Text(tab, font=("Consolas", 9), wrap=tk.NONE, bg="#f8fafc", relief=tk.SOLID, bd=1)
        st_scroll = ttk.Scrollbar(tab, command=self.stats_text.yview)
        self.stats_text.configure(yscrollcommand=st_scroll.set)
        st_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.stats_text.pack(fill=tk.BOTH, expand=True)

    def refresh_all(self) -> None:
        sections = ["All"] + self.book.list_sections()
        self.section_combo["values"] = sections
        if self.section_filter_var.get() not in sections:
            self.section_filter_var.set("All")

        for item in self.student_tree.get_children():
            self.student_tree.delete(item)

        sort_by = self.sort_by_var.get()
        reverse = sort_by in ("percentage", "gpa")
        students = self.book.list_students(
            class_section=self.section_filter_var.get(),
            sort_by=sort_by,
            reverse=reverse,
        )
        q = self.search_var.get().strip().casefold()
        if q:
            students = [
                s
                for s in students
                if q in s.student_id.casefold()
                or q in s.name.casefold()
                or q in s.class_section.casefold()
                or q in s.email.casefold()
            ]

        for s in students:
            total_str = f"{s.total_marks:.0f}/{s.total_max_marks:.0f}" if s.scores else "-"
            self.student_tree.insert(
                "",
                tk.END,
                iid=s.student_id,
                values=(
                    s.student_id,
                    s.name,
                    s.class_section,
                    total_str,
                    f"{s.percentage:.1f}%",
                    s.letter_grade,
                    f"{s.gpa:.2f}",
                    f"{s.gpa_percentage:.1f}%",
                ),
            )

        # Refresh Class Statistics tab
        sec_arg = self.section_filter_var.get()
        self.stats_text.configure(state=tk.NORMAL)
        self.stats_text.delete("1.0", tk.END)
        self.stats_text.insert("1.0", format_class_summary(self.book, class_section=sec_arg))
        self.stats_text.configure(state=tk.DISABLED)

        if self.selected_student_id and self.book.get_student(self.selected_student_id) is not None:
            if self.student_tree.exists(self.selected_student_id):
                self.student_tree.selection_set(self.selected_student_id)
            self._load_student_details(self.selected_student_id)
        else:
            self._clear_student_details()

        self.status_var.set(
            f"Showing {len(students)} of {len(self.book)} student(s) | Data file: {self.book.file_path}"
        )

    def _on_student_select(self, _event: tk.Event) -> None:
        sel = self.student_tree.selection()
        if not sel:
            return
        self.selected_student_id = sel[0]
        self._load_student_details(sel[0])

    def _load_student_details(self, student_id: str) -> None:
        student = self.book.get_student(student_id)
        if student is None:
            return
        self.sid_var.set(student.student_id)
        self.name_var.set(student.name)
        self.section_var.set(student.class_section)
        self.email_var.set(student.email)

        self.upd_student_btn.configure(state=tk.NORMAL)
        self.del_student_btn.configure(state=tk.NORMAL)
        self.set_score_btn.configure(state=tk.NORMAL)
        self.del_score_btn.configure(state=tk.NORMAL)

        for row in self.score_tree.get_children():
            self.score_tree.delete(row)

        for subj in sorted(student.scores.values(), key=lambda x: x.subject.casefold()):
            self.score_tree.insert(
                "",
                tk.END,
                iid=subj.subject,
                values=(
                    subj.subject,
                    f"{subj.score:.1f}",
                    f"{subj.max_score:.1f}",
                    f"{subj.percentage:.1f}%",
                    subj.letter_grade,
                    f"{subj.grade_point:.2f}",
                ),
            )

        status = "PASS" if student.passed else ("NO SCORES" if not student.scores else "FAIL")
        self.student_summary_var.set(
            f"Total: {student.total_marks:.1f}/{student.total_max_marks:.1f} | "
            f"Overall: {student.percentage:.2f}% ({student.letter_grade}) | "
            f"GPA: {student.gpa:.2f}/4.00 ({student.gpa_percentage:.1f}%) | Status: {status}"
        )

        self.report_text.configure(state=tk.NORMAL)
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert("1.0", format_student_report_card(self.book, student.student_id))
        self.report_text.configure(state=tk.DISABLED)

    def _clear_student_details(self) -> None:
        self.selected_student_id = None
        for row in self.score_tree.get_children():
            self.score_tree.delete(row)
        self.upd_student_btn.configure(state=tk.DISABLED)
        self.del_student_btn.configure(state=tk.DISABLED)
        self.set_score_btn.configure(state=tk.DISABLED)
        self.del_score_btn.configure(state=tk.DISABLED)
        self.student_summary_var.set("Select or add a student to manage marks.")
        self.report_text.configure(state=tk.NORMAL)
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert("1.0", "Select a student from the left list to preview their report card.")
        self.report_text.configure(state=tk.DISABLED)

    def _on_score_select(self, _event: tk.Event) -> None:
        sel = self.score_tree.selection()
        if not sel or self.selected_student_id is None:
            return
        student = self.book.get_student(self.selected_student_id)
        if student is None:
            return
        entry = student.scores.get(sel[0])
        if entry is not None:
            self.subject_var.set(entry.subject)
            self.score_var.set(f"{entry.score:g}")
            self.max_score_var.set(f"{entry.max_score:g}")

    def clear_profile_form(self) -> None:
        self.sid_var.set("")
        self.name_var.set("")
        self.section_var.set("Grade 10-A")
        self.email_var.set("")
        self.subject_var.set("")
        self.score_var.set("")
        self.max_score_var.set("100")
        self.student_tree.selection_remove(*self.student_tree.selection())
        self._clear_student_details()

    def add_student(self) -> None:
        try:
            student = self.book.add_student(
                student_id=self.sid_var.get(),
                name=self.name_var.get(),
                class_section=self.section_var.get(),
                email=self.email_var.get(),
            )
        except ValueError as exc:
            messagebox.showerror("Add Student Error", str(exc))
            return
        self.selected_student_id = student.student_id
        self.refresh_all()

    def update_student(self) -> None:
        if not self.selected_student_id:
            return
        try:
            self.book.update_student(
                self.selected_student_id,
                name=self.name_var.get(),
                class_section=self.section_var.get(),
                email=self.email_var.get(),
            )
        except (ValueError, KeyError) as exc:
            messagebox.showerror("Update Profile Error", str(exc))
            return
        self.refresh_all()

    def delete_student(self) -> None:
        if not self.selected_student_id:
            return
        student = self.book.get_student(self.selected_student_id)
        if student is None:
            return
        if not messagebox.askyesno("Confirm Delete", f"Delete student '{student.name}' ({student.student_id})?"):
            return
        self.book.delete_student(student.student_id)
        self.clear_profile_form()
        self.refresh_all()

    def save_score(self) -> None:
        if not self.selected_student_id:
            return
        try:
            score_val = float(self.score_var.get())
            max_val = float(self.max_score_var.get() or "100")
            self.book.set_score(self.selected_student_id, self.subject_var.get(), score_val, max_val)
        except (ValueError, KeyError) as exc:
            messagebox.showerror("Score Error", str(exc))
            return
        self.subject_var.set("")
        self.score_var.set("")
        self.refresh_all()

    def delete_score(self) -> None:
        if not self.selected_student_id:
            return
        subj = self.subject_var.get().strip()
        if not subj:
            sel = self.score_tree.selection()
            if sel:
                subj = sel[0]
        if not subj:
            messagebox.showinfo("Select Subject", "Select or type a subject name to delete.")
            return
        try:
            self.book.delete_score(self.selected_student_id, subj)
        except KeyError as exc:
            messagebox.showerror("Delete Score Error", str(exc))
            return
        self.subject_var.set("")
        self.score_var.set("")
        self.refresh_all()

    def export_txt_report(self) -> None:
        if not self.selected_student_id:
            messagebox.showinfo("No Student Selected", "Please select a student first.")
            return
        default_name = f"report_card_{self.selected_student_id}.txt"
        path = filedialog.asksaveasfilename(
            title="Export Report Card (.txt)",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=(("Text files", "*.txt"), ("All files", "*.*")),
        )
        if not path:
            return
        saved = export_report_card_txt(self.book, self.selected_student_id, path)
        messagebox.showinfo("Exported", f"Report card saved to:\n{saved}")

    def export_html_report(self) -> None:
        if not self.selected_student_id:
            messagebox.showinfo("No Student Selected", "Please select a student first.")
            return
        default_name = f"report_card_{self.selected_student_id}.html"
        path = filedialog.asksaveasfilename(
            title="Export Printable Report Card (.html)",
            defaultextension=".html",
            initialfile=default_name,
            filetypes=(("HTML files", "*.html"), ("All files", "*.*")),
        )
        if not path:
            return
        saved = export_report_card_html(self.book, self.selected_student_id, path)
        messagebox.showinfo("Exported", f"Printable HTML report card saved to:\n{saved}")

    def export_csv(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Export Class Summary (.csv)",
            defaultextension=".csv",
            initialfile="class_summary.csv",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
        )
        if not path:
            return
        saved = export_class_csv(self.book, path, class_section=self.section_filter_var.get())
        messagebox.showinfo("Exported", f"Class summary CSV saved to:\n{saved}")

    def load_demo(self) -> None:
        added = self.book.load_demo_data()
        self.refresh_all()
        messagebox.showinfo("Demo Data", f"Loaded {added} demo student profile(s).")


def run_gui(file_path: Optional[str] = None, load_demo: bool = False) -> None:
    root = tk.Tk()
    GradeManagementGUI(root, file_path=file_path, load_demo=load_demo)
    root.mainloop()
