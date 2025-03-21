# """
# Main module for GenAI website scraper and database manager.

# This module orchestrates the scraping of GenAI websites from various sources,
# processes the data, performs intersection and union analyses, and manages
# the insertion of data into the database.

# The module uses custom scrapers for different sources, handles file-based
# sources, and provides logging for each step of the process.
# """

import pandas as pd
import numpy as np
from logging_config import setup_logging
from typing import List, Tuple, Dict, Callable
from scraper.sources.awesome_github import scrape_awesome_github
from scraper.sources.gpte import scrape_gpte
from scraper.sources.ai_collection_github import scrape_ai_collection_github
from scraper.main import scrape_and_insert, process_file_source, perform_analyses
from db.operations import insert_gen_ai_websites, delete_all_tables, create_tables, drop_and_create_tables, insert_genai_blocked_or_not, drop_specific_table
from db.connection import get_db_session
from zscaler.test_zscaler_block import check_and_update_blocked_status, check_blocked_urls

# Set up logging
logger = setup_logging()

def main():
    """
    Main function to orchestrate the scraping, analysis, and database operations.
    """

    logger.info("Starting main function")

    ## Uncomment the following lines if necessary
    #################################################

    drop_specific_table("genai_blocked_or_not")

    ## Create tables if they don't exist
    create_tables()

    ## Or, if you want to reset the database schema:
    #drop_and_create_tables()
    
    # delete_all_tables()
    #################################################

    ############### START OF STEP 1. ####################

    """
    Scraping our sources
    """

    # Define sources to be scraped
    scrapers: List[Tuple[Callable[[], pd.DataFrame], str]] = [
        (scrape_awesome_github, "Awesome GitHub"),
        (scrape_ai_collection_github, "AI Collection GitHub"),
        (scrape_gpte, "GPTE")
    ]

    # Handle sources that are read from files
    file_sources: List[Tuple[str, str, Callable[[str], pd.DataFrame]]] = [
        # ("taaft_genai.csv", "TAAFT", pd.read_csv),
        ("scraper/sources/aixploria_generative_ai_websites_resolved.xlsx", "Aixploria", pd.read_excel)
    ]

    # Scrape and insert data from each source
    dataframes = {}
    for scraper_func, source_name in scrapers:
        dataframes[source_name] = scrape_and_insert(scraper_func, source_name)

    # for filename, source_name, read_func in file_sources:
    #     dataframes[source_name] = process_file_source(filename, source_name, read_func)

    # Perform analyses: intersection and union of sources
    perform_analyses(dataframes)

    # Combine all dataframes
    all_websites = pd.concat(dataframes.values(), ignore_index=True)
    
    # Remove duplicates based on website_url
    all_websites = all_websites.drop_duplicates(subset=['website_url'])


    ############### END OF STEP 1. ####################

    ############### START OF STEP 2. ##################

    """
    Updating genai websites in genai_blocked_or_not table
    Then checking if the websites are now blocked or not
    """

    insert_genai_blocked_or_not(all_websites)

    with get_db_session() as session:
        check_and_update_blocked_status(session, check_blocked_urls)

    ############### END OF STEP 2. ##################

    logger.info("URL collection, database update, and analyses completed.")

if __name__ == "__main__":
    main()