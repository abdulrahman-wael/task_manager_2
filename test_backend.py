# make this better by inculding more granular tests and parametrized ones.
# also you can add user journey (integrated) tests in another script

from os import getenv
from dotenv import load_dotenv
import pytest
from fastapi import testclient
from sqlmodel import create_engine, Session, SQLModel

from backend import app, get_one_session, Task

load_dotenv()
test_engine = create_engine(getenv("TEST_DATABASE_URL"))


def get_test_session():
    with Session(test_engine) as session:
        yield session


app.dependency_overrides[get_one_session] = get_test_session
client = testclient.TestClient(app)


@pytest.fixture(autouse=True)
def start_and_end():
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        tasks = [
            Task(id=1, title=" messy TITLE", description="First description"),
            Task(id=2, title="Second title"),
            Task(id=10, title="LAST TITLE", completed=True),
        ]
        for task in tasks:
            session.add(task)
        session.commit()

    yield
    SQLModel.metadata.drop_all(test_engine)


def test_creating_tasks():
    response = client.post(
        getenv("API_URL"),
        json={"title": " TEST TITLE ", "description": "somedescription"},
    )
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == 11
    assert data["title"] == "Test Title"
    assert data["description"] == "somedescription"
    assert not data["completed"]


def test_getting_tasks():
    response = client.get(getenv("API_URL"))
    data = response.json()

    assert response.status_code == 200
    assert data is not None
    assert len(data) > 2


def test_getting_one_task():
    response = client.get(f"{getenv('API_URL')}1")
    data = response.json()

    assert response.status_code == 200
    assert data["id"] == 1


def test_updating_one_task():
    response = client.patch(
        f"{getenv('API_URL')}10", json={"title": "updated TITLE", "completed": True}
    )
    data = response.json()
    # how to check that I cannot change the id?

    assert response.status_code == 200
    assert data["id"] is not None
    assert data["title"] == "Updated Title"
    assert data["description"] is None
    assert data["completed"]


def test_deleting_one_task():
    response = client.delete(f"{getenv('API_URL')}1")
    data = response.json()

    assert response.status_code == 200
    assert data == {"status": "ok"}
