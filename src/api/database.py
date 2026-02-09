import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Load environment variables from .env file
# Keeps database credentials out of the codebase
load_dotenv()

# Read database connection URL from environment variables
DATABASE_URL = os.getenv("DATABASE_URL")


engine = create_engine(DATABASE_URL)

# Session factory used across the application
SessionLocal = sessionmaker(bind=engine)

def get_db():
    # Dependency that provides a database session per request
  
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
