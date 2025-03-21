"""
Database operations module for GenAI website scraper and manager.

This module provides functions for interacting with the database, including
inserting data into tables, deleting tables, and managing the database schema.
It uses SQLAlchemy for database operations and pandas for data handling.

The module includes operations for:
- Inserting GenAI websites data
- Inserting whitelist data
- Deleting specific tables
- Deleting all tables

It also handles logging and error management for database operations.
"""

from sqlalchemy.exc import IntegrityError
from db.connection import create_engine, get_db_session, get_db_url
from db.models import GenAIWebsite, Whitelist, Base, is_blocked_by_zscaler
from db.config import DBSettings
from sqlalchemy import inspect, Table
import logging
import pandas as pd
import logging
from datetime import datetime

logger = logging.getLogger()

def create_tables():
    """
    Create all tables defined in the SQLAlchemy models.

    This function uses the database connection settings from DBSettings
    to create an engine and then creates all tables defined in the Base metadata.
    If the tables already exist, it will not recreate them.

    Raises:
        SQLAlchemyError: If there's an error connecting to the database or creating tables.
    """
    logger.info("Starting to create tables")
    try:
        engine = create_engine(get_db_url())
        Base.metadata.create_all(engine)
        logger.info("All tables have been created successfully")
    except Exception as e:
        logger.error(f"Error creating tables: {str(e)}")
        raise

def drop_and_create_tables():
    """
    Drop all existing tables and recreate them.

    This function is useful for resetting the database schema. It drops all existing
    tables and then recreates them based on the current model definitions.

    Raises:
        SQLAlchemyError: If there's an error connecting to the database or manipulating tables.
    """
    logger.info("Starting to drop and recreate all tables")
    try:
        engine = create_engine(get_db_url())
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        logger.info("All tables have been dropped and recreated successfully")
    except Exception as e:
        logger.error(f"Error dropping and recreating tables: {str(e)}")
        raise


def create_specific_table(table_name: str) -> None:
    """
    Create a specific table in the database.

    This function creates the specified table if it's defined in the Base metadata.
    It logs the process and any errors that occur during the creation.

    Args:
        table_name (str): The name of the table to create.

    Raises:
        ValueError: If the table is not defined in the models.
        Exception: Any unexpected errors during the creation process.
    """
    logger.info(f"Attempting to create table: {table_name}")
    engine = create_engine(get_db_url())
    
    try:
        table = Base.metadata.tables.get(table_name)
        if table is None:
            logger.error(f"Table '{table_name}' is not defined in the models.")
            raise ValueError(f"Table '{table_name}' is not defined in the models.")

        table.create(engine, checkfirst=True)
        logger.info(f"Table '{table_name}' has been successfully created.")
    except Exception as e:
        logger.error(f"Error creating table '{table_name}': {str(e)}")
        raise

def drop_specific_table(table_name: str) -> None:
    """
    Drop a specific table from the database.

    This function drops the specified table if it exists in the database and is defined
    in the Base metadata. It logs the process and any errors that occur during the deletion.

    Args:
        table_name (str): The name of the table to drop.

    Raises:
        ValueError: If the table doesn't exist in the database or is not defined in the models.
        Exception: Any unexpected errors during the deletion process.
    """
    logger.info(f"Attempting to drop table: {table_name}")
    engine = create_engine(get_db_url())
    
    inspector = inspect(engine)
    if table_name not in inspector.get_table_names():
        logger.error(f"Table '{table_name}' does not exist in the database.")
        raise ValueError(f"Table '{table_name}' does not exist in the database.")

    try:
        table = Base.metadata.tables.get(table_name)
        if table is None:
            logger.error(f"Table '{table_name}' is not defined in the models.")
            raise ValueError(f"Table '{table_name}' is not defined in the models.")

        table.drop(engine)
        logger.info(f"Table '{table_name}' has been successfully dropped.")
    except Exception as e:
        logger.error(f"Error dropping table '{table_name}': {str(e)}")
        raise


def insert_gen_ai_websites(websites_df: pd.DataFrame) -> None:
    logger.info(f"Starting insertion of {len(websites_df)} GenAI websites")
    successful_insertions = 0
    duplicates = 0
    errors = 0

    with get_db_session() as session:
        for index, row in websites_df.iterrows():
            try:
                website = GenAIWebsite(
                    website_name=row.get('website_name', ''),
                    website_url=row['website_url'],
                    website_description=row.get('website_description', ''),
                    scraping_datetime=row.get('scraping_datetime', datetime.now())
                )
                session.add(website)
                session.flush()
                successful_insertions += 1
                logger.debug(f"Inserted website: {row['website_url']}")
            except IntegrityError:
                session.rollback()  # Roll back only this failed insertion
                duplicates += 1
                logger.warning(f"Duplicate entry for URL: {row['website_url']}")
            except Exception as e:
                session.rollback()  # Roll back only this failed insertion
                errors += 1
                logger.error(f"Error inserting row {index}: {row}. Error: {str(e)}")
            
            # Commit after each successful insertion or skipped duplicate
            session.commit()

    logger.info(f"Finished inserting GenAI websites. "
                f"Successful: {successful_insertions}, "
                f"Duplicates: {duplicates}, "
                f"Errors: {errors}")
    

def insert_genai_blocked_or_not(websites_df : pd.DataFrame) -> None:
    logger.info(f"Starting insertion of {len(websites_df)} GenAI websites")
    with get_db_session() as session:
        for index, row in websites_df.iterrows():
            try:
                genai_blocked_or_not = is_blocked_by_zscaler(
                    #website_id=row.get('website_id', ''),
                    website_url=row['website_url'],
                    scraping_datetime=row.get('scraping_datetime', datetime.now())
                )
                session.add(genai_blocked_or_not)
                session.flush()
                logger.debug(f"Inserted website: {row['website_url']}")
            except IntegrityError:
                session.rollback()  # Roll back only this failed insertion
            except Exception as e:
                session.rollback()  # Roll back only this failed insertion
                logger.error(f"Error inserting row {index}: {row}. Error: {str(e)}")
            
            # Commit after each successful insertion or skipped duplicate
            session.commit()

    logger.info(f"Finished inserting GenAI websites. ")

def insert_whitelist(whitelist_df: pd.DataFrame) -> None:
    """
    Insert whitelist data into the database.

    This function iterates through a DataFrame of whitelist data and inserts
    each row into the whitelist table. It handles duplicate entries and logs
    any errors that occur during the insertion process.

    Args:
        whitelist_df (pd.DataFrame): DataFrame containing whitelist data.
            Expected columns: 'domain', 'status'

    Raises:
        Exception: Any unexpected errors during database operations.
    """
    logger.info(f"Starting insertion of {len(whitelist_df)} whitelist entries")
    with get_db_session() as session:
        for index, row in whitelist_df.iterrows():
            whitelist = Whitelist(
                domain=row['domain'],
                status=row['status']
            )
            try:
                session.add(whitelist)
                session.flush()
                logger.debug(f"Inserted whitelist entry: {row['domain']}")
            except IntegrityError:
                session.rollback()
                logger.warning(f"Duplicate entry for domain: {row['domain']}")
            except Exception as e:
                session.rollback()
                logger.error(f"Error inserting row {index}: {row}. Error: {str(e)}")
                raise
    logger.info("Finished inserting whitelist entries")


def delete_table(table_name: str) -> None:
    """
    Delete a specific table from the database.

    This function checks if the specified table exists in the database
    and drops it if found. It logs the process and any errors that occur.

    Args:
        table_name (str): The name of the table to delete.

    Raises:
        ValueError: If the table doesn't exist in the database or is not defined in the models.
        Exception: Any unexpected errors during the deletion process.
    """
    logger.info(f"Attempting to delete table: {table_name}")
    with get_db_session() as session:
        inspector = inspect(session.bind)
        if table_name not in inspector.get_table_names():
            logger.error(f"Table '{table_name}' does not exist in the database.")
            raise ValueError(f"Table '{table_name}' does not exist in the database.")

        try:
            table = Base.metadata.tables.get(table_name)
            if table is None:
                logger.error(f"Table '{table_name}' is not defined in the models.")
                raise ValueError(f"Table '{table_name}' is not defined in the models.")

            table.drop(session.bind)
            logger.info(f"Table '{table_name}' has been successfully deleted.")
        except Exception as e:
            logger.error(f"Error deleting table '{table_name}': {str(e)}")
            raise

def delete_all_tables() -> None:
    """
    Delete all tables from the database.

    This function drops all tables defined in the Base metadata. It logs the process
    and any errors that occur during the deletion.

    Raises:
        Exception: Any unexpected errors during the deletion process.
    """
    logger.info("Attempting to delete all tables")
    with get_db_session() as session:
        try:
            Base.metadata.drop_all(session.bind)
            logger.info("All tables have been successfully deleted.")
        except Exception as e:
            logger.error(f"Error deleting all tables: {str(e)}")
            raise

def query_and_print_table(table_name: str) -> pd.DataFrame:
    """
    Query all data from a specified table and return as a DataFrame.

    This function retrieves all records from the specified table and
    returns them as a pandas DataFrame. It also logs the process and any errors.

    Args:
        table_name (str): The name of the table to query.

    Returns:
        pd.DataFrame: A DataFrame containing all records from the specified table.

    Raises:
        ValueError: If the table doesn't exist in the database.
        Exception: Any unexpected errors during the query process.
    """
    logger.info(f"Querying all data from table: {table_name}")
    with get_db_session() as session:
        inspector = inspect(session.bind)
        if table_name not in inspector.get_table_names():
            logger.error(f"Table '{table_name}' does not exist in the database.")
            raise ValueError(f"Table '{table_name}' does not exist in the database.")

        try:
            table = Base.metadata.tables.get(table_name)
            if table is None:
                logger.error(f"Table '{table_name}' is not defined in the models.")
                raise ValueError(f"Table '{table_name}' is not defined in the models.")

            query = session.query(table)
            df = pd.read_sql(query.statement, session.bind)
            logger.info(f"Successfully queried {len(df)} records from '{table_name}'")
            return df
        except Exception as e:
            logger.error(f"Error querying table '{table_name}': {str(e)}")
            raise
