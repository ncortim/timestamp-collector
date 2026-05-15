from fastapi import FastAPI, APIRouter, Query, Depends

from typing import Annotated
from sqlmodel import Session, SQLModel, select
from .db.database import engine
from .models.timestamp import Timestamp

app = FastAPI()


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


router = APIRouter(prefix="/timestamps", tags=["Timestamps"])


@router.get(
    "/",
    summary="Get latest timestamps",
    description="Fetches the most recent timestamps stored in the SQLite",
)
async def timestamps(
    session: SessionDep,
    number: int = Query(
        10, description="Number of timestamps to return (default is 10)"
    ),
) -> list[Timestamp]:
    """
    Return the latest N timestamps from the database.

    - **number**: number of timestamps to return (must be positive)
    """
    timestamps = session.exec(select(Timestamp).order_by(Timestamp.id.desc()).limit(number))
    print(type(timestamps))
    print(timestamps)
    return timestamps


app.include_router(router)
