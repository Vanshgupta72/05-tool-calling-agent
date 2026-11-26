# Student Marks Analyzer

A reusable marks-analysis module and interactive CLI. It is also registered as an optional function in the parent tool-calling agent.

## Features
- Validate subject marks from 0 to 100.
- Calculate total, average, minimum, maximum and unique marks.
- Subject-wise Pass/Fail results and pass/fail counts.
- Configurable pass threshold (default: 33).

## Run from the repository root
```powershell
python -m student_marks_analyzer.main
```

## Reuse as a module
```python
from student_marks_analyzer.analyzer import analyze_marks

report = analyze_marks({"Python": 80, "DBMS": 65, "AI": 30})
print(report["average"])
```
