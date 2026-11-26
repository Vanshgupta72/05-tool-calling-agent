name = "Vansh"

marks = [20, 30, 40, 30, 79]

total = 0

for x in marks:
    total += x

avg = total / len(marks)

marks.sort()
min_marks = marks[0]
max_marks = marks[len(marks)-1]

unique_marks = set(marks)

subject_marks = {
    "Python": 20,
    "ML": 30,
    "DBMS": 40,
    "AI": 30,
    "Maths": 79
}

# for keys in  subject_marks.keys():
#     print(keys)

# for items in  subject_marks.items():
#     print(items)

result = { }

for keys in subject_marks.keys():
    if subject_marks[keys]>=33:
        result[keys]="Pass"
    else:
        result[keys]="Fail"

print(result)


