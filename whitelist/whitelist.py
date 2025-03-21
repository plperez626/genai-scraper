"""
Main module for GenAI website scraper and database manager.

This module orchestrates the scraping of GenAI websites from various sources,
processes the data, performs intersection and union analyses, and manages
the insertion of data into the database.

The module uses custom scrapers for different sources, handles file-based
sources, and provides logging for each step of the process.
"""

import sys
import os
import pandas as pd
import numpy as np
from typing import List, Dict, Callable, Tuple
from scraper.awesome_github import scrape_awesome_github
from scraper.gpte import scrape_gpte
from scraper.taaft import collect_taaft_urls
from scraper.ai_collection_github import scrape_ai_collection_github
from scraper.intersect_sources import create_intersection_matrix, test_all_intersections
from scraper.union_sources import create_union_matrix, test_all_unions
from db.operations import insert_gen_ai_websites, delete_all_tables, create_tables, drop_and_create_tables
from logging_config import setup_logging

# Set up logging
logger = setup_logging()

def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and standardize the input DataFrame.

    This function performs the following operations:
    - Replaces 'nan' strings with NaN
    - Drops rows where website_url is NaN
    - Replaces NaN with None for database compatibility
    - Ensures all required columns exist
    - Selects only the required columns

    Args:
        df (pd.DataFrame): The input DataFrame to clean.

    Returns:
        pd.DataFrame: The cleaned DataFrame.
    """
    logger.info("Cleaning DataFrame...")
    df = df.replace('nan', np.nan)
    df = df.dropna(subset=['website_url'])
    df = df.where(pd.notnull(df), None)
    
    required_columns = ['website_name', 'website_url', 'website_description']
    for col in required_columns:
        if col not in df.columns:
            df[col] = None
    
    df = df[required_columns]
    
    logger.info(f"DataFrame cleaned. Remaining rows: {len(df)}")
    return df

def scrape_and_insert(scraper_func: Callable[[], pd.DataFrame], source_name: str) -> pd.DataFrame:
    """
    Scrape data from a source, clean it, and insert into the database.

    Args:
        scraper_func (Callable[[], pd.DataFrame]): Function to scrape data from a source.
        source_name (str): Name of the data source for logging purposes.

    Returns:
        pd.DataFrame: The scraped and cleaned DataFrame.

    Raises:
        Exception: Any exception that occurs during the process is logged and re-raised.
    """
    logger.info(f"Starting scraping process for {source_name}")
    try:
        df = scraper_func()
        df = clean_dataframe(df)
        logger.info(f"Scraped {len(df)} entries from {source_name}")
        insert_gen_ai_websites(df)
        logger.info(f"Inserted data from {source_name} into database")
        return df
    except Exception as e:
        logger.error(f"Error processing {source_name}: {str(e)}")
        raise

def process_file_source(filename: str, source_name: str, read_func: Callable[[str], pd.DataFrame]) -> pd.DataFrame:
    """
    Process data from a file source, clean it, and insert into the database.

    Args:
        filename (str): Name of the file to read.
        source_name (str): Name of the data source for logging purposes.
        read_func (Callable[[str], pd.DataFrame]): Function to read the file (e.g., pd.read_csv).

    Returns:
        pd.DataFrame: The processed and cleaned DataFrame.

    Raises:
        Exception: Any exception that occurs during the process is logged and re-raised.
    """
    logger.info(f"Processing {source_name} from file: {filename}")
    try:
        df = read_func(filename)
        df = clean_dataframe(df)
        logger.info(f"Read {len(df)} entries from {source_name}")
        insert_gen_ai_websites(df)
        logger.info(f"Inserted data from {source_name} into database")
        return df
    except Exception as e:
        logger.error(f"Error processing {source_name}: {str(e)}")
        raise

def main():
    """
    Main function to orchestrate the scraping, analysis, and database operations.
    """
    logger.info("Starting main function")

    # Create tables if they don't exist
    #create_tables()

    # Or, if you want to reset the database schema:
    drop_and_create_tables()

    # Uncomment the following lines if you want to delete all existing tables
    # logger.info("Attempting to delete all tables")
    # delete_all_tables()
    # logger.info("Finished deleting all tables")

    # Define scrapers
    scrapers: List[Tuple[Callable[[], pd.DataFrame], str]] = [
        (collect_cda_csv, "CDA")
    ]

    # Scrape and insert data from each source
    dataframes = {}
    for scraper_func, source_name in scrapers:
        dataframes[source_name] = scrape_and_insert(scraper_func, source_name)

    # Handle sources that are read from files
    file_sources: List[Tuple[str, str, Callable[[str], pd.DataFrame]]] = [
        # ("taaft_genai.csv", "TAAFT", pd.read_csv),
        ("scraper/aixploria_generative_ai_websites_resolved.xlsx", "Aixploria", pd.read_excel)
    ]

    for filename, source_name, read_func in file_sources:
        dataframes[source_name] = process_file_source(filename, source_name, read_func)

    logger.info("URL collection, database update, and analyses completed.")

if __name__ == "__main__":
    main()