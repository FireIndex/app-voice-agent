"""The database connection that every API tool shares."""

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()  # puts DATABASE_URL into os.environ

# One engine for the whole app: it keeps connections open and reuses them
engine = create_engine(os.environ["DATABASE_URL"])
