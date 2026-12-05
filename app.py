
import streamlit as st
import pandas as pd
import json
import ast
from datetime import datetime, timedelta

# ---------------------------------------
# 1. APPLICATION CONFIGURATION
# ---------------------------------------

st.set_page_config(
    page_title="AI Personal Plan Tracker",
    page_icon="📅",
    layout="wide"
)

st.title("AI-Based Personal Plan Tracking System")
st.caption("Personal planning, task tracking and dynamic rescheduling")

# ---------------------------------------
# 2. JSON PARSER
# ---------------------------------------

def parse_output(value):

    if isinstance(value, dict):
        return value

    try:
        return json.loads(value)
    except (ValueError, TypeError):

        try:
            return ast.literal_eval(value)
        except (ValueError, SyntaxError, TypeError):
            return {}


# ---------------------------------------
# 3. EXTRACT TASKS FROM CSV
# ---------------------------------------

def extract_tasks(uploaded_file):

    original_df = pd.read_csv(uploaded_file)

    if not {"input", "output"}.issubset(original_df.columns):
        raise ValueError(
            "CSV must contain input and output columns."
        )

    records = []

    for plan_number, (_, row) in enumerate(
        original_df.iterrows()
    ):

        data = parse_output(row["output"])

        items = data.get("items", [])

        for item_number, item in enumerate(items):

            if not isinstance(item, dict):
                continue

            priority = str(
                item.get("priority", "Medium")
            ).title()

            if priority not in ["High", "Medium", "Low"]:
                priority = "Medium"

            records.append({

                "task_id": f"{plan_number}_{item_number}",

                "plan_title": data.get(
                    "title", f"Plan {plan_number + 1}"
                ),

                "category": data.get(
                    "category", "General"
                ),

                "task_name": item.get(
                    "task", "Untitled Task"
                ),

                "priority": priority,

                "estimated_hours": float(
                    item.get("estimated_hours", 1)
                ),

                "days_until_due": int(
                    item.get("days_until_due", 3)
                ),

                "urgency": int(
                    item.get(
                        "urgency",
                        {"High": 5, "Medium": 3, "Low": 1}[priority]
                    )
                ),

                "status": (
                    "Completed"
                    if item.get("done", False)
                    else "Pending"
                )
            })

    return pd.DataFrame(records)


# ---------------------------------------
# 4. PRIORITY CALCULATION
# ---------------------------------------

def calculate_priority(df):

    df = df.copy()

    priority_values = {
        "High": 30,
        "Medium": 20,
        "Low": 10
    }

    df["priority_score"] = (

        df["priority"].map(priority_values).fillna(10)

        + df["urgency"] * 5

        + 20 / (df["days_until_due"] + 1)
    )

    return df


# ---------------------------------------
# 5. DAILY SCHEDULE GENERATION
# ---------------------------------------

def generate_schedule(
    tasks,
    start_time="08:00",
    available_hours=8
):

    tasks = calculate_priority(tasks)

    pending = tasks[
        tasks["status"] == "Pending"
    ].copy()

    pending = pending.sort_values(
        by=["priority_score", "days_until_due"],
        ascending=[False, True]
    )

    current_time = datetime.strptime(
        start_time, "%H:%M"
    )

    remaining_hours = available_hours

    schedule = []
    unscheduled = []

    for _, task in pending.iterrows():

        duration = float(task["estimated_hours"])

        if duration <= 0:
            continue

        if duration <= remaining_hours:

            end_time = current_time + timedelta(
                hours=duration
            )

            schedule.append({

                "Task": task["task_name"],

                "Priority": task["priority"],

                "Start": current_time.strftime("%H:%M"),

                "End": end_time.strftime("%H:%M"),

                "Duration": duration,

                "Status": "Scheduled"
            })

            current_time = end_time

            remaining_hours -= duration

        else:

            unscheduled.append(task["task_name"])

    return pd.DataFrame(schedule), unscheduled


# ---------------------------------------
# 6. SESSION STATE
# ---------------------------------------

if "tasks" not in st.session_state:
    st.session_state.tasks = None


# ---------------------------------------
# 7. DATASET UPLOAD
# ---------------------------------------

st.sidebar.header("Dataset")

uploaded_file = st.sidebar.file_uploader(
    "Upload your personal planning CSV",
    type=["csv"]
)

if uploaded_file is not None:

    if st.sidebar.button("Load Dataset"):

        try:

            st.session_state.tasks = extract_tasks(
                uploaded_file
            )

            st.sidebar.success("Dataset loaded successfully!")

        except Exception as e:

            st.sidebar.error(str(e))


if st.session_state.tasks is None:

    st.info(
        "Upload your CSV dataset to begin using the personal planner."
    )

    st.stop()


# ---------------------------------------
# 8. SELECT PERSONAL PLAN
# ---------------------------------------

df = st.session_state.tasks

plans = df["plan_title"].dropna().unique().tolist()

selected_plan = st.sidebar.selectbox(
    "Select Personal Plan",
    plans
)

plan_df = df[
    df["plan_title"] == selected_plan
].copy()


st.header(f"📋 {selected_plan}")


# ---------------------------------------
# 9. DASHBOARD METRICS
# ---------------------------------------

total_tasks = len(plan_df)

completed_tasks = len(
    plan_df[plan_df["status"] == "Completed"]
)

pending_tasks = len(
    plan_df[plan_df["status"] == "Pending"]
)

completion_rate = (
    completed_tasks / total_tasks * 100
    if total_tasks > 0 else 0
)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Tasks", total_tasks)

col2.metric("Completed", completed_tasks)

col3.metric("Pending", pending_tasks)

col4.metric("Completion", f"{completion_rate:.1f}%")


st.progress(completion_rate / 100)


# ---------------------------------------
# 10. DISPLAY TASKS
# ---------------------------------------

st.subheader("Task Management")

display_columns = [
    "task_name",
    "priority",
    "estimated_hours",
    "days_until_due",
    "status"
]

st.dataframe(
    plan_df[display_columns],
    use_container_width=True,
    hide_index=True
)


# ---------------------------------------
# 11. ADD NEW TASK
# ---------------------------------------

st.subheader("Add New Task")

with st.form("add_task_form"):

    new_task_name = st.text_input("Task Name")

    new_priority = st.selectbox(
        "Priority",
        ["High", "Medium", "Low"]
    )

    new_duration = st.number_input(
        "Estimated Hours",
        min_value=0.25,
        max_value=24.0,
        value=1.0,
        step=0.25
    )

    new_due = st.number_input(
        "Days Until Due",
        min_value=0,
        value=3
    )

    new_urgency = st.slider(
        "Urgency",
        1, 5, 3
    )

    add_button = st.form_submit_button("Add Task")

    if add_button:

        if new_task_name.strip():

            new_record = {

                "task_id": f"new_{len(df)}",

                "plan_title": selected_plan,

                "category": "General",

                "task_name": new_task_name,

                "priority": new_priority,

                "estimated_hours": new_duration,

                "days_until_due": new_due,

                "urgency": new_urgency,

                "status": "Pending"
            }

            st.session_state.tasks = pd.concat(
                [
                    st.session_state.tasks,
                    pd.DataFrame([new_record])
                ],
                ignore_index=True
            )

            st.success("New task added!")

            st.rerun()

        else:

            st.warning("Please enter a task name.")


# ---------------------------------------
# 12. CHANGE PRIORITY
# ---------------------------------------

st.subheader("Change Task Priority")

pending_df = plan_df[
    plan_df["status"] == "Pending"
]

if not pending_df.empty:

    task_options = pending_df["task_id"].tolist()

    task_labels = dict(
        zip(
            pending_df["task_id"],
            pending_df["task_name"]
        )
    )

    selected_id = st.selectbox(
        "Select Task",
        task_options,
        format_func=lambda x: task_labels[x],
        key="priority_task"
    )

    changed_priority = st.selectbox(
        "New Priority",
        ["High", "Medium", "Low"],
        key="changed_priority"
    )

    if st.button("Update Priority"):

        idx = (
            st.session_state.tasks["task_id"]
            == selected_id
        )

        st.session_state.tasks.loc[
            idx, "priority"
        ] = changed_priority

        st.success("Priority updated!")

        st.rerun()


# ---------------------------------------
# 13. REPORT TASK DELAY
# ---------------------------------------

st.subheader("Report Task Delay")

if not pending_df.empty:

    delay_id = st.selectbox(
        "Select Delayed Task",
        pending_df["task_id"].tolist(),
        format_func=lambda x: task_labels.get(
            x, x
        ),
        key="delay_task"
    )

    extra_hours = st.number_input(
        "Additional Hours Required",
        min_value=0.25,
        max_value=24.0,
        value=1.0,
        step=0.25
    )

    if st.button("Update Delayed Task"):

        idx = (
            st.session_state.tasks["task_id"]
            == delay_id
        )

        st.session_state.tasks.loc[
            idx, "estimated_hours"
        ] += extra_hours

        st.success(
            "Task duration updated. Generate a new schedule."
        )

        st.rerun()


# ---------------------------------------
# 14. MARK TASK COMPLETED
# ---------------------------------------

st.subheader("Update Task Status")

if not plan_df.empty:

    status_id = st.selectbox(
        "Select Task",
        plan_df["task_id"].tolist(),
        format_func=lambda x: (
            plan_df.loc[
                plan_df["task_id"] == x,
                "task_name"
            ].iloc[0]
        ),
        key="status_task"
    )

    if st.button("Mark as Completed"):

        idx = (
            st.session_state.tasks["task_id"]
            == status_id
        )

        st.session_state.tasks.loc[
            idx, "status"
        ] = "Completed"

        st.success("Task marked as completed!")

        st.rerun()


# ---------------------------------------
# 15. GENERATE DYNAMIC SCHEDULE
# ---------------------------------------

st.header("Daily AI Schedule")

col1, col2 = st.columns(2)

with col1:

    start_time = st.time_input(
        "Starting Time",
        value=datetime.strptime(
            "08:00", "%H:%M"
        ).time()
    )

with col2:

    available_hours = st.number_input(
        "Available Working Hours",
        min_value=1,
        max_value=24,
        value=8
    )


if st.button("Generate / Update Schedule"):

    current_plan = st.session_state.tasks[
        st.session_state.tasks["plan_title"]
        == selected_plan
    ].copy()

    schedule, unscheduled = generate_schedule(
        current_plan,
        start_time=start_time.strftime("%H:%M"),
        available_hours=available_hours
    )

    st.session_state["schedule"] = schedule

    st.session_state["unscheduled"] = unscheduled

    st.session_state["schedule_plan"] = selected_plan


if (
    "schedule" in st.session_state
    and st.session_state.get("schedule_plan") == selected_plan
):

    st.subheader("Updated Schedule")

    st.dataframe(
        st.session_state["schedule"],
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Unscheduled Tasks")

    unscheduled = st.session_state["unscheduled"]

    if unscheduled:

        for task in unscheduled:
            st.warning(task)

    else:

        st.success("All pending tasks have been scheduled!")


# ---------------------------------------
# 16. SAVE UPDATED DATA
# ---------------------------------------

st.header("Export Updated Data")

csv_data = st.session_state.tasks.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Updated Tasks CSV",
    data=csv_data,
    file_name="updated_personal_tasks.csv",
    mime="text/csv"
)

st.success("Personal Plan Tracker is ready.")
