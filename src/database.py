import sqlite3

DB_NAME = "planner.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def create_table():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            duration INTEGER NOT NULL,
            priority INTEGER NOT NULL,
            deadline TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            category TEXT DEFAULT 'General',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def add_task(title, duration, priority, deadline, category):
    conn = get_connection()

    conn.execute("""
        INSERT INTO tasks
        (title, duration, priority, deadline, category)
        VALUES (?, ?, ?, ?, ?)
    """, (title, duration, priority, deadline, category))

    conn.commit()
    conn.close()


def get_tasks():
    conn = get_connection()

    cursor = conn.execute("""
        SELECT id, title, duration, priority,
               deadline, status, category
        FROM tasks
    """)

    rows = cursor.fetchall()
    conn.close()

    columns = [
        "id", "title", "duration", "priority",
        "deadline", "status", "category"
    ]

    return rows, columns


def update_status(task_id, status):
    conn = get_connection()

    conn.execute("""
        UPDATE tasks
        SET status = ?
        WHERE id = ?
    """, (status, task_id))

    conn.commit()
    conn.close()


def delete_task(task_id):
    conn = get_connection()

    conn.execute("""
        DELETE FROM tasks WHERE id = ?
    """, (task_id,))

    conn.commit()
    conn.close()


def update_task_duration(task_id, duration):
    conn = get_connection()

    conn.execute("""
        UPDATE tasks
        SET duration = ?
        WHERE id = ?
    """, (duration, task_id))

    conn.commit()
    conn.close()