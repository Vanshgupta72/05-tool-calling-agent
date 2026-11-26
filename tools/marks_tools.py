"""Adapter exposing the marks analyzer as an agent tool."""
from student_marks_analyzer.analyzer import analyze_marks

def analyze_student_marks(subject_marks, pass_mark=33):
    """Analyze a mapping of subject names to marks and return summary statistics."""
    return analyze_marks(subject_marks, pass_mark=pass_mark)
