from datetime import datetime


def calculate_urgency(deadline):
    now = datetime.now()

    deadline = datetime.strptime(
        deadline, "%Y-%m-%d %H:%M"
    )

    remaining_hours = (
        deadline - now
    ).total_seconds() / 3600

    if remaining_hours <= 0:
        return 100

    # Urgency increases as the deadline approaches.
    urgency = 100 / (1 + remaining_hours)

    return min(100, urgency)


def calculate_duration_score(duration):
    """
    Shorter tasks receive a small preference,
    but duration does not dominate priority.
    """
    return max(0, 100 - duration / 5)


def calculate_priority_score(task):
    priority = task["priority"]
    duration = task["duration"]
    deadline = task["deadline"]

    urgency = calculate_urgency(deadline)
    duration_score = calculate_duration_score(duration)

    # Scale user priority from 1-5 into 0-100.
    importance = priority * 20

    risk = urgency

    score = (
        0.40 * importance
        + 0.35 * urgency
        + 0.15 * risk
        + 0.10 * duration_score
    )

    return round(score, 2)


def prioritize_tasks(tasks):
    for task in tasks:
        task["score"] = calculate_priority_score(task)

    return sorted(
        tasks,
        key=lambda task: task["score"],
        reverse=True
    )