"""Interactive command-line application for the student marks analyzer."""
import argparse
from .analyzer import print_report

def main():
    parser = argparse.ArgumentParser(description="Analyze marks for multiple subjects.")
    parser.parse_args()
    student_name = input("Enter student name: ").strip() or "Student"
    subject_marks = {}
    print("Enter subject marks. Type 'done' as the subject name to finish.")
    while True:
        subject = input("Subject: ").strip()
        if subject.casefold() == "done":
            break
        if not subject:
            print("Subject name cannot be empty.")
            continue
        if subject.casefold() in {name.casefold() for name in subject_marks}:
            print("This subject has already been entered.")
            continue
        try:
            marks = float(input(f"Marks for {subject} (0-100): "))
            if not 0 <= marks <= 100:
                raise ValueError
            subject_marks[subject] = marks
        except ValueError:
            print("Please enter a valid mark between 0 and 100.")
    try:
        print_report(student_name, subject_marks)
    except ValueError as exc:
        print(f"Cannot generate report: {exc}")

if __name__ == "__main__":
    main()
