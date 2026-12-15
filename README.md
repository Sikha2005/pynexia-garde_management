# Student Grade Management System

An administrator-focused Python application for managing student profiles, multi-subject academic marks, GPA/percentage calculations, class-wide statistics, and printable/exportable performance report cards.

## Features
- **Student & Score CRUD**: Add, update, search, and delete student profiles and subject score entries (`grades.json` atomic persistence).
- **Automated Calculations**: Computes total marks, overall percentage, letter grades (`A+` through `F`), 4.0-scale GPA, GPA percentage, class rank, and pass/fail status.
- **Class-Wide Analytics**: Calculates class average, median, highest/lowest percentage, average GPA & GPA %, pass rate, grade distribution, and subject-wise averages.
- **Printable & Exportable Reports**: Generates formatted plain-text (`.txt`) and print-ready `.html` student report cards, plus `.csv` class-wide summary exports.
- **Dual Modes**: Full Tkinter Administrator Dashboard (`--mode gui`) and Interactive Terminal CLI (`--mode terminal`).

## How to Run
Open **Windows PowerShell** (or the IDE terminal) inside `C:\Users\srust\.gemini\antigravity\scratch\student-grade-management`:

- **Administrator Dashboard (GUI, Default):**
  ```powershell
  python main.py --mode gui --demo
  ```
- **Interactive Terminal CLI:**
  ```powershell
  python main.py --mode terminal --demo
  ```

## Running Tests
```powershell
python -m unittest -v test_grade_system.py
```
