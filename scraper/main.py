import pandas as pd
import numpy as np
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import logging
from typing import List, Callable, Dict
from db.operations import insert_gen_ai_websites
from utils.intersect_sources import create_intersection_matrix, test_all_intersections
from utils.union_sources import create_union_matrix, test_all_unions

logger = logging.getLogger()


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

def perform_analyses(dataframes: Dict[str, pd.DataFrame]):
    """
    Perform intersection and union analyses on the scraped data.

    Args:
        dataframes (Dict[str, pd.DataFrame]): Dictionary of DataFrames from different sources.
    """
    logger.info("Performing intersection and union analyses")
    
    # Union matrix
    union_sources = create_union_matrix(dataframes)
    logger.info("Union matrix created")
    print(union_sources)

    # Test all combinations of unions
    test_all_unions(dataframes)
    logger.info("Union tests completed")

    # Intersect matrix
    intersec_sources = create_intersection_matrix(dataframes)
    logger.info("Intersection matrix created")
    print(intersec_sources)

    # Test all combinations of intersections
    test_all_intersections(dataframes)
    logger.info("Intersection tests completed")