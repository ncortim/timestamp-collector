import os
from sqlmodel import create_engine

from ..core.config import settings

sqlite_file_name = os.path.join(settings.db_path, settings.db_name)
sqlite_url = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)
