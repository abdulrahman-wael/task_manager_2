"""
A Task manager API
===========
This application can be used as an api to create, store, retreive, update, and delete tasks stored in a database.

Features:
- CRUD operations for tasks
- Input Sanitization and validation
- health checking available

Author: Abdulrahman Wael
Date: 2025-12-26
"""

from os import getenv
import dotenv
from typing import Annotated
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Query, HTTPException
from pydantic import BaseModel, field_validator
from sqlmodel import Field, Session, create_engine, SQLModel, select

dotenv.load_dotenv()
if getenv("DATABASE_URL") is None:
    """ check if the env var DATABASE_URL is set in a .env file or not.

    Raises:
        ValueError: the value cannot be None and mush be str or url.
    """
    raise ValueError("DATABASE_URL env var cannot be None")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """lifespan creating the metadata for connecting to the database.

    this function will be used to fill out the lifespan attribute of the fastapi app .. it's function is doing things (creating metadata in this case) before the execution of any operation with the fastapi app then things just before the program execution ends.

    Args:
        app (FastAPI): fastapi framework app.
    """
    SQLModel.metadata.create_all(engine)
    yield


app = FastAPI(debug=True, lifespan=lifespan)


class BaseTask(BaseModel):
    """BaseTask the basis of all pydantic models used in the program

    This pydatnic model is a child of the BaseModel class from pydantic. It contains 3 fields (title, description, completed) which are common in all other data models used throughout the program.

    Args:
        BaseModel (pydantic class): pydatic BaseModel class used to validate data types.

    Raises:
        ValueError: input (title) cannot be None
        ValueError: input (title) cannot be empty

    """
    title: str
    description: str | None = None
    completed: bool | None = False

    @field_validator("title")
    def test_title(cls, value):
        if value is None:
            raise ValueError("Title cannot be None")
        if not value.strip():
            raise ValueError("Title cannot be empty")
        cleaned = value.strip().lower().title()
        return cleaned


class CreateTask(BaseTask):
    """CreateTask pydantic model used when the user creates a new task

    this model have the same args and validation as the BaseTask model and is used with the post action to /tasks/

    Args:
        BaseTask (BaseModel): pydatnic BaseModel child
    """
    pass


class UpdateTask(BaseTask):
    """UpdateTask pydatic model used when the user updates the task

    when the user updates the task they might update fields and leave others, that's why we need a separate model that have all fields defaulting to None.

    Args:
        BaseTask (BaseModel): pydantic BaseModel child
    """
    title: str | None = None
    description: str | None = None
    completed: bool | None = None


class Task(SQLModel, table=True):
    """Task The Model used to store data to the sqlite database.

    That's a child to the SQLModel class used to connect with the database. SQLModel is built on top of SQLAlchemy.

    Args:
        SQLModel (sqlmodel.main.SQLModel): a package built on top of SQLAlchemy for the same purpose.
        table (bool, optional): For treating the model as a database table. Defaults to True.
    """
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field()
    description: str | None = Field(default=None)
    completed: bool | None = Field(default=False)


engine = create_engine(getenv("DATABASE_URL"))


def get_one_session():
    """get_one_session yield one session by the engine.

    this function is used as a dependency of the fastapi app to automatically create one session per request.

    Yields:
        session: one session using the engine to connect the database to the app.
    """
    with Session(engine) as session:
        yield session


sessionDep = Annotated[Session, Depends(get_one_session)]


@app.post("/tasks/")
async def posting(session: sessionDep, input_task: CreateTask):
    """create one task

    this function works in async mode to take user input (CreateTask .. details needed to create one task) and then store them to the database in a Task (model) format. The session is used to connect to the database.

    Args:
        session (sessionDep): session dependency for the fastapi app
        input_task (CreateTask): model with data needed to create one task

    Returns:
        Task: the model stored to the database (contains Id which is calculated automatically)
    """
    task = Task.model_validate(input_task)
    session.add(task)
    session.commit()
    session.refresh(task)
    print(task)
    return task


@app.get("/tasks/")
async def getting_all(
    session: sessionDep, limit: Annotated[int, Query(le=100)] = 100, offset: int = 0
) -> list[Task]:
    """getting_all: display the tasks from the database to the user with a specific limit and after a specific offset


    Args:
        session (sessionDep): fastapi app session dependency
        limit (Annotated[int, Query, optional): how much tasks you want to display at once? Defaults to 100)]=100.
        offset (int, optional): start displaying tasks after this offset. Defaults to 0.

    Returns:
        list[Task]: of list of Tasks from the database.
    Example:
        >>> GET /tasks/
        [{"id":1, "title":"Some Title", "description":"Some discription", "completed":False}, {"id":2, ..}]
    """
    all = session.exec(select(Task).limit(limit).offset(offset)).all()
    return all


@app.get("/tasks/{id}")
async def getting_one(session: sessionDep, id: int):
    """getting_one: returns one task only from the database which have the input id specified

    Args:
        session (sessionDep): fastapi app session dependency
        id (int): the id of the task we want from the database.

    Raises:
        HTTPException: the id provided is not found in the database.

    Returns:
        Task: one Task model returned from the database.
    """
    task = session.exec(
        select(Task).where(Task.id == id)
    ).one_or_none()  # = session.get(Task, target_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task with id: {id} is not found")
    return task


@app.patch("/tasks/{id}")
async def updating(session: sessionDep, id: int, updates: UpdateTask):
    """updating: updating the info of the tasks stored in the database.

    after storing tasks to the database we might want to change the title or description or even checkoff the task.

    Args:
        session (sessionDep): fastapi app session dependency
        id (int): the id of the task we want to update
        updates (UpdateTask): the data we want to update

    Raises:
        HTTPException: the id of the task is not found in the database

    Returns:
        task: the updated task with all the info related to it (updated or not)
    """
    task = session.exec(
        select(Task).where(Task.id == id)
    ).one_or_none()  # = session.get(Task, target_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task with id: {id} is not found")
    dump = updates.model_dump(exclude_unset=True)
    task.sqlmodel_update(dump)
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@app.delete("/tasks/{id}")
async def deleting(session: sessionDep, id: int):
    """deleting: delete one task (with the id provided) from the database.

    Args:
        session (sessionDep): fastapi app session dependency
        id (int): the id of the task we want to delete

    Raises:
        HTTPException: the id provided is not in the database.

    Returns:
        dict: if the task is deleted the status is now ok.
    """
    task = session.get(Task, id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task with id {id} is not there")
    session.delete(task)
    session.commit()
    return {"status": "ok"}

@app.get('/health/')
async def health_check():
    """health_check: checks if the program is running and healthy.

    apps that are dependent on this api can check if it's healthy or not by a get request to /health/

    Returns:
        dict: if the application is up and running the status is now: healthy
    """
    return {'status': 'healthy'}