from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import contextlib
import logging
from db.config import DBSettings

logger = logging.getLogger(__name__)

def get_db_url():
    """
    Construct and return the database URL using settings from DBSettings.

    Returns:
        str: A formatted PostgreSQL connection string.
    """
    settings = DBSettings()
    return settings.get_database_url()

# Create SQLAlchemy engine
engine = create_engine(get_db_url())

# Create a configured "Session" class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@contextlib.contextmanager
def get_db_session():
    """
    Context manager for database sessions.

    This function creates a new SQLAlchemy session and handles commit/rollback operations.
    It ensures that the session is properly closed after use, even if an exception occurs.

    Yields:
        Session: An active SQLAlchemy database session.

    Raises:
        Exception: Any exception that occurs during database operations is re-raised after rollback.
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

def test_db_connection():
    """
    Test the database connection by executing a simple query.

    Returns:
        bool: True if the connection was successful, False otherwise.
    """
    try:
        with get_db_session() as session:
            result = session.execute(text("SELECT 1"))
            assert result.scalar() == 1
        logger.info("Successfully connected to the database.")
        return True
    except Exception as e:
        logger.error(f"Failed to connect to the database: {str(e)}")
        return False

if __name__ == "__main__":
    if test_db_connection():
        print("Database connection successful!")
    else:
        print("Failed to connect to the database.")