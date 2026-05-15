from datetime import datetime, timezone

from sqlmodel import Field, SQLModel

from sqlalchemy import DateTime


class Timestamp(SQLModel, table=True):
    __tablename__ = "timestamps"

    id: int | None = Field(default=None, primary_key=True)
    # name: str
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),
        index=True,
    )
