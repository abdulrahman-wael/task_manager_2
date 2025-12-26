from os import getenv
from dotenv import load_dotenv
import streamlit as st
import requests

load_dotenv()
if getenv("DATABASE_URL") is None:
    raise ValueError("DATABASE_URL env var cannot be None")


st.set_page_config("TASKME", page_icon="💯")
st.title("TASKme")

st.header("All tasks")

col1, col2 = st.columns([1, 2])

with col1:
    show_completed = st.checkbox("Show completed", key="?")
with col2:
    limit = st.slider(label="Tasks to show", min_value=5, max_value=50, value=20)

with st.sidebar:
    st.header("Create new task")
    title = st.text_input(
        label="Task title", placeholder="Enter task title", max_chars=50
    )
    description = st.text_area(
        label="Description", placeholder="Optional description..", max_chars=300
    )
    create_task_button = st.button(label="create task", type="primary")
    if create_task_button:
        if not title.strip():
            st.error("title field cannot be empty")
        else:
            response = requests.post(
                getenv("API_URL"), json={"title": title, "description": description}
            )
            if response.status_code == 200:
                st.success(
                    f"Task with id: {response.json()['id']} is successfully created"
                )
            else:
                st.error(f"Failed: {response.text}")

tasks = requests.get(f"{getenv('API_URL')}?limit={limit}").json()
if not tasks:  # not working
    st.info("No tasks yet")
else:
    for task in tasks:
        if not show_completed and task["completed"]:
            continue

        with st.expander(
            label=f"[ {task['id']} ] {task['title']}",
            expanded=False,
            icon=f"{'💯' if task['completed'] else '❌'}",
        ):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.write(
                    f"{task['description'] if task['description'] else 'No description available'}"
                )
            with col2:
                toggle = st.button(
                    label=f"{'not yet done' if task['completed'] else 'done'}",
                    key=f"toggle_task_{task['id']}",
                )
                if toggle:
                    response = requests.patch(
                        f"{getenv('API_URL')}{task['id']}",
                        json={"completed": not task["completed"]},
                    )
                    if response.ok:
                        st.rerun()
            with col3:
                delete = st.button(label="delete", key=f"delete_task_{task['id']}")
                if delete:
                    response = requests.delete(f"{getenv('API_URL')}{task['id']}")
                    if response.ok:
                        st.rerun()
