
from datetime import datetime, timedelta
from ortools.sat.python import cp_model

from prioritizer import prioritize_tasks


def create_schedule(tasks, start_time, end_time):
    """
    Generate an optimized schedule using OR-Tools CP-SAT.
    Tasks are scheduled according to their priority scores
    and deadlines.
    """

    model = cp_model.CpModel()

    start_dt = datetime.strptime(
        start_time, "%Y-%m-%d %H:%M"
    )

    end_dt = datetime.strptime(
        end_time, "%Y-%m-%d %H:%M"
    )

    total_minutes = int(
        (end_dt - start_dt).total_seconds() / 60
    )

    if total_minutes <= 0:
        raise ValueError("Invalid working time range.")

    intervals = []
    task_variables = []
    objective_terms = []

    for i, task in enumerate(tasks):

        duration = int(task["duration"])

        if duration <= 0 or duration > total_minutes:
            continue

        start = model.NewIntVar(
            0,
            total_minutes - duration,
            f"start_{i}"
        )

        end = model.NewIntVar(
            duration,
            total_minutes,
            f"end_{i}"
        )

        scheduled = model.NewBoolVar(
            f"scheduled_{i}"
        )

        interval = model.NewOptionalIntervalVar(
            start,
            duration,
            end,
            scheduled,
            f"interval_{i}"
        )

        deadline_dt = datetime.strptime(
            task["deadline"], "%Y-%m-%d %H:%M"
        )

        deadline_minutes = int(
            (deadline_dt - start_dt).total_seconds() / 60
        )

        # A task cannot be scheduled after its deadline.
        if deadline_minutes < duration:
            model.Add(scheduled == 0)
        else:
            model.Add(
                end <= min(deadline_minutes, total_minutes)
            ).OnlyEnforceIf(scheduled)

        intervals.append(interval)

        task_variables.append({
            "task": task,
            "start": start,
            "end": end,
            "scheduled": scheduled
        })

        # Reward scheduling high-priority tasks.
        value = max(0, int(float(task["score"]) * 100))

        objective_terms.append(value * scheduled)

    if not task_variables:
        return []

    model.AddNoOverlap(intervals)

    model.Maximize(sum(objective_terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10

    status = solver.Solve(model)

    result = []

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):

        for item in task_variables:

            if solver.Value(item["scheduled"]) == 1:

                task_start = start_dt + timedelta(
                    minutes=solver.Value(item["start"])
                )

                task_end = start_dt + timedelta(
                    minutes=solver.Value(item["end"])
                )

                task = item["task"]

                result.append({
                    "title": task["title"],
                    "start": task_start.strftime("%H:%M"),
                    "end": task_end.strftime("%H:%M"),
                    "duration": task["duration"],
                    "priority": task["priority"],
                    "score": task["score"],
                    "deadline": task["deadline"],
                    "category": task.get("category", "General")
                })

    result.sort(key=lambda x: x["start"])

    return result


def reschedule_tasks(tasks, start_time, end_time):
    """
    Reschedule pending tasks when circumstances change.

    Completed tasks are excluded.
    Priority scores are recalculated.
    A new optimized schedule is generated.
    """

    pending_tasks = [
        task for task in tasks
        if task["status"].lower() != "completed"
    ]

    if not pending_tasks:
        return []

    # Recalculate priority scores.
    ranked_tasks = prioritize_tasks(pending_tasks)

    # Generate a new schedule.
    new_schedule = create_schedule(
        ranked_tasks,
        start_time,
        end_time
    )

    return new_schedule
