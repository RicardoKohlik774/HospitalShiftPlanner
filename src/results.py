from html import escape

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Schedules</title>
<style>
body {{ font-family: sans-serif; margin: 30px; }}
table {{ border-collapse: collapse; margin-bottom: 30px; page-break-inside: avoid; }}
th, td {{ border: 1px solid #999; padding: 6px 14px; text-align: left; }}
th {{ background: #e4eef7; }}
</style>
</head>
<body>
<h1>{title}</h1>
<p>Shown: {shown}</p>
{tables}
</body>
</html>
"""


def get_doctors(shifts, schedule, day, name):
    doctors = []
    for shift, group in zip(shifts, schedule):
        if shift["day"] == day and shift["name"] == name:
            doctors += group
    return escape(", ".join(doctors))


def create_table(shifts, schedule):
    names = list(dict.fromkeys(shift["name"] for shift in shifts))
    days = dict.fromkeys((shift["day"], shift["weekday"]) for shift in shifts)

    header = "".join(f"<th>{escape(name)}</th>" for name in names)
    rows = [f"<tr><th></th>{header}</tr>"]
    for day, weekday in days:
        cells = "".join(f"<td>{get_doctors(shifts, schedule, day, name)}</td>" for name in names)
        rows.append(f"<tr><th>{day + 1} {weekday}</th>{cells}</tr>")

    return "<table>\n" + "\n".join(rows) + "\n</table>"


def save_results(path, title, shifts, schedules):
    tables = []
    for number, schedule in enumerate(schedules, 1):
        tables.append(f"<h2>Schedule {number}</h2>\n{create_table(shifts, schedule)}")

    page = PAGE.format(title=escape(title), shown=len(schedules), tables="\n".join(tables))
    path.parent.mkdir(exist_ok=True)
    path.write_text(page, encoding="utf-8")
