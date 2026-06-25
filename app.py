import streamlit as st
import pandas as pd
import os
import plotly.graph_objects as go

def load_tasks():
    if os.path.exists("data/tasks.csv"):
        return pd.read_csv("data/tasks.csv")
    else:
        return pd.DataFrame(columns=["Task", "Assignee", "Status", "Sprint", "Points", "Due Date"])

def save_tasks(df):
    df.to_csv("data/tasks.csv", index=False)

st.title("Agile Project Tracker")

# Sidebar - Add a task
st.sidebar.header("Add New Task")
task_name = st.sidebar.text_input("Task Name")
assignee = st.sidebar.text_input("Assignee Name")
status = st.sidebar.selectbox("Status", ["To Do", "In Progress", "Done"])
sprint = st.sidebar.number_input("Sprint Number", min_value=1, max_value=10, value=1)
points = st.sidebar.number_input("Story Points", min_value=1, max_value=13, value=3)
due_date = st.sidebar.date_input("Due Date")

if st.sidebar.button("Add Task"):
    if task_name:
        tasks = load_tasks()
        new_task = pd.DataFrame([[task_name, assignee, status, sprint, points, due_date]],
                        columns=["Task", "Assignee", "Status", "Sprint", "Points", "Due Date"])
        tasks = pd.concat([tasks, new_task], ignore_index=True)
        save_tasks(tasks)
        st.sidebar.success("Task added!")

# Sidebar - Filter
st.sidebar.header("Filter Tasks")
status_filter = st.sidebar.multiselect(
    "Filter by Status",
    ["To Do", "In Progress", "Done"],
    default=["To Do", "In Progress", "Done"]
)

sprint_filter = st.sidebar.multiselect(
    "Filter by Sprint",
    options=list(range(1, 11)),
    default=list(range(1, 11))
)

# Main area - Show tasks
st.header("Current Tasks")
tasks = load_tasks()

# Sidebar - Delete a task
st.sidebar.header("Delete a Task")
if not tasks.empty:
    task_to_delete = st.sidebar.selectbox(
        "Select Task to Delete",
        tasks["Task"].tolist(),
        key="delete_select"
    )
    if st.sidebar.button("Delete Task"):
        tasks = tasks[tasks["Task"] != task_to_delete]
        save_tasks(tasks)
        st.sidebar.success("Task deleted!")
        st.rerun()
else:
    st.sidebar.write("No tasks to delete.")

# Sidebar - Edit task status
st.sidebar.header("Update Task Status")
if not tasks.empty:
    task_to_update = st.sidebar.selectbox(
        "Select Task to Update",
        tasks["Task"].tolist(),
        key="update_select"
    )
    new_status = st.sidebar.selectbox(
        "New Status",
        ["To Do", "In Progress", "Done"],
        key="update_status"
    )
    if st.sidebar.button("Update Status"):
        tasks.loc[tasks["Task"] == task_to_update, "Status"] = new_status
        save_tasks(tasks)
        st.sidebar.success("Status updated!")
        st.rerun()
else:
    st.sidebar.write("No tasks to update.")

if tasks.empty:
    st.write("No tasks yet. Add one in the sidebar!")
else:
    filtered = tasks.copy()

    if status_filter:
        filtered = filtered[filtered["Status"].isin(status_filter)]

    if sprint_filter:
        filtered = filtered[filtered["Sprint"].isin(sprint_filter)]

    st.dataframe(filtered)

    # Overdue alert
    today = pd.Timestamp.today().normalize()
    filtered["Due Date"] = pd.to_datetime(filtered["Due Date"])
    overdue = filtered[(filtered["Due Date"] < today) & (filtered["Status"] != "Done")]

    if not overdue.empty:
        st.warning(f"⚠️ {len(overdue)} overdue task(s)!")
        st.dataframe(overdue[["Task", "Assignee", "Due Date", "Status"]])

    # Summary metrics
    st.subheader("Summary")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Tasks", len(filtered))
    col2.metric("Total Story Points", filtered["Points"].sum())
    col3.metric("Tasks Done", len(filtered[filtered["Status"] == "Done"]))
    col4.metric("Team Size", filtered["Assignee"].nunique())

    # Workload by assignee
    st.subheader("Workload by Assignee")
    workload = filtered.groupby("Assignee")["Points"].sum().reset_index()
    workload.columns = ["Assignee", "Total Points"]

    fig3 = go.Figure()
    fig3.add_trace(go.Bar(
        x=workload["Assignee"],
        y=workload["Total Points"],
        marker_color="purple"
    ))
    fig3.update_layout(
        title="Story Points per Team Member",
        xaxis_title="Assignee",
        yaxis_title="Total Story Points"
    )
    st.plotly_chart(fig3)

    # Burndown Chart
    st.subheader("Sprint Burndown Chart")
    sprint_selected = st.selectbox("Select Sprint to View", sorted(filtered["Sprint"].unique()))
    sprint_tasks = filtered[filtered["Sprint"] == sprint_selected]
    total_points = sprint_tasks["Points"].sum()
    done_points = sprint_tasks[sprint_tasks["Status"] == "Done"]["Points"].sum()
    remaining_points = total_points - done_points

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=["Total Points", "Done Points", "Remaining Points"],
        y=[total_points, done_points, remaining_points],
        marker_color=["blue", "green", "red"]
    ))
    fig.update_layout(
        title=f"Sprint {sprint_selected} Burndown",
        yaxis_title="Story Points",
        xaxis_title="Status"
    )
    st.plotly_chart(fig)

    # Velocity Chart
    st.subheader("Team Velocity")
    velocity = filtered[filtered["Status"] == "Done"].groupby("Sprint")["Points"].sum().reset_index()
    velocity.columns = ["Sprint", "Completed Points"]

    if not velocity.empty:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=velocity["Sprint"],
            y=velocity["Completed Points"],
            mode="lines+markers",
            line=dict(color="green", width=2),
            marker=dict(size=8)
        ))
        fig2.update_layout(
            title="Team Velocity Per Sprint",
            xaxis_title="Sprint",
            yaxis_title="Completed Story Points",
            xaxis=dict(tickmode="linear")
        )
        st.plotly_chart(fig2)
        avg_velocity = velocity["Completed Points"].mean()
        st.metric("Average Velocity", f"{avg_velocity:.1f} points per sprint")
    else:
        st.write("No completed tasks yet to show velocity.")