import pytest

from src.agent import execute_tool
from student_marks_analyzer.analyzer import analyze_marks, print_report


def test_marks_tool_rejects_more_than_fifty_subjects():
    marks = {f"Subject {index}": 70 for index in range(51)}
    with pytest.raises(ValueError, match="At most 50"):
        execute_tool("analyze_student_marks", {"subject_marks": marks})
    with pytest.raises(ValueError, match="At most 50"):
        analyze_marks(marks)


def test_marks_tool_rejects_overlong_subject_names():
    marks = {"S" * 81: 70}
    with pytest.raises(ValueError, match="at most 80"):
        execute_tool("analyze_student_marks", {"subject_marks": marks})
    with pytest.raises(ValueError, match="at most 80"):
        analyze_marks(marks)


def test_marks_tool_rejects_non_string_subject_names():
    with pytest.raises(ValueError, match="must be strings"):
        analyze_marks({123: 70})


def test_print_report_uses_normalized_subject_names(capsys):
    report = print_report("Student", {"  Python  ": 80, "DBMS": 60})
    output = capsys.readouterr().out

    assert "Python: 80/100 — Pass" in output
    assert report["results"] == {"Python": "Pass", "DBMS": "Pass"}


def test_marks_tool_rejects_duplicate_names_after_trimming():
    with pytest.raises(ValueError, match="Duplicate subject"):
        analyze_marks({"Python": 80, " Python ": 90})
