from database import create_table, add_task, get_tasks

create_table()

add_task(
    title="Prepare Python lecture",
    duration=60,
    priority=4,
    deadline="2026-11-30 14:00",
    category="Teaching"
)

rows, columns = get_tasks()

print(columns)

for task in rows:
    print(task)