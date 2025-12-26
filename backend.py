from os import getenv
import dotenv
from typing import Annotated
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Query, HTTPException
from pydantic import BaseModel, field_validator
from sqlmodel import Field, Session, create_engine, SQLModel, select

dotenv.load_dotenv()
if getenv("DATABASE_URL") is None:
    raise ValueError("DATABASE_URL env var cannot be None")


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    yield


app = FastAPI(debug=True, lifespan=lifespan)


class BaseTask(BaseModel):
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
    pass


class UpdateTask(BaseTask):
    title: str | None = None
    description: str | None = None
    completed: bool | None = None


class Task(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field()
    description: str | None = Field(default=None)
    completed: bool | None = Field(default=False)


engine = create_engine(getenv("DATABASE_URL"))


def get_one_session():
    with Session(engine) as session:
        yield session


sessionDep = Annotated[Session, Depends(get_one_session)]


@app.post("/tasks/")
async def posting(session: sessionDep, input_task: CreateTask):
    task = Task.model_validate(input_task)
    session.add(task)
    session.commit()
    session.refresh(task)
    print(task)
    return task


@app.get("/tasks/")
async def getting_all(
    session: sessionDep, limit: Annotated[int, Query(le=100)] = 100, offset: int = 0
):
    all = session.exec(select(Task).limit(limit).offset(offset)).all()
    return all


@app.get("/tasks/{id}")
async def getting_one(session: sessionDep, id: int):
    task = session.exec(
        select(Task).where(Task.id == id)
    ).one_or_none()  # = session.get(Task, target_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task with id: {id} is not found")
    return task


@app.patch("/tasks/{id}")
async def updating(session: sessionDep, id: int, updates: UpdateTask):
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
    task = session.get(Task, id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task with id {id} is not there")
    session.delete(task)
    session.commit()
    return {"status": "ok"}

@app.get('/health/')
async def health_check():
    return {'status': 'healthy'}