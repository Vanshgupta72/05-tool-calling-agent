"""Core validation and reporting logic for student marks."""
import math
from numbers import Real
from statistics import mean


MAX_SUBJECTS = 50
MAX_SUBJECT_NAME_LENGTH = 80


def validate_marks(subject_marks):
    if not isinstance(subject_marks, dict) or not subject_marks:
        raise ValueError("Provide at least one subject and its marks.")
    if len(subject_marks) > MAX_SUBJECTS:
        raise ValueError(f"At most {MAX_SUBJECTS} subjects can be analyzed.")

    cleaned = {}
    for subject, marks in subject_marks.items():
        if not isinstance(subject, str):
            raise ValueError("Subject names must be strings.")
        name = subject.strip()
        if not name:
            raise ValueError("Subject name cannot be empty.")
        if len(name) > MAX_SUBJECT_NAME_LENGTH:
            raise ValueError(
                f"Subject names must be at most {MAX_SUBJECT_NAME_LENGTH} characters."
            )
        if isinstance(marks, bool) or not isinstance(marks, Real):
            raise ValueError(f"Marks for {name} must be numeric.")
        if not math.isfinite(float(marks)) or not 0 <= marks <= 100:
            raise ValueError(f"Marks for {name} must be a finite number between 0 and 100.")
        if name in cleaned:
            raise ValueError(f"Duplicate subject name after trimming: {name}.")
        cleaned[name] = float(marks)
    return cleaned


def analyze_marks(subject_marks, pass_mark=33):
    marks = validate_marks(subject_marks)
    if (isinstance(pass_mark, bool) or not isinstance(pass_mark, Real)
            or not math.isfinite(float(pass_mark)) or not 0 <= pass_mark <= 100):
        raise ValueError("Pass mark must be a finite number between 0 and 100.")

    values = list(marks.values())
    results = {
        subject: ("Pass" if score >= pass_mark else "Fail")
        for subject, score in marks.items()
    }
    return {
        "total": sum(values),
        "average": mean(values),
        "minimum": min(values),
        "maximum": max(values),
        "unique_marks": sorted(set(values)),
        "results": results,
        "passed": sum(status == "Pass" for status in results.values()),
        "failed": sum(status == "Fail" for status in results.values()),
    }


def print_report(student_name, subject_marks, pass_mark=33):
    marks = validate_marks(subject_marks)
    report = analyze_marks(marks, pass_mark)
    print(f"\n===== RESULT REPORT: {student_name} =====")
    for subject, score in marks.items():
        status = report["results"][subject]
        print(f"{subject}: {score:g}/100 — {status}")
    print(f'Total: {report["total"]:g}')
    print(f'Average: {report["average"]:.2f}')
    print(f'Minimum: {report["minimum"]:g}')
    print(f'Maximum: {report["maximum"]:g}')
    print(f'Passed subjects: {report["passed"]}')
    print(f'Failed subjects: {report["failed"]}')
    return report
