import pandas as pd
import numpy as np
from collectors.github_collector import collect_github_urls
from collectors.gpte_collector import collect_gpte_urls
from database.rds_writer import write_to_rds
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def clean_dataframe(df):
    logger.info("Cleaning DataFrame...")
    # Replace 'nan' strings with NaN
    df = df.replace('nan', np.nan)
    
    # Drop rows where website_link is NaN (we need this to be non-null)
    df = df.dropna(subset=['website_link'])
    
    # Replace NaN with None (which will become NULL in MySQL) for other columns
    df = df.where(pd.notnull(df), None)
    
    logger.info(f"DataFrame cleaned. Remaining rows: {len(df)}")
    return df

def main():
    logger.info("Starting URL collection process...")
    
    # Collect URLs from different sources
    github_urls = collect_github_urls()
    gpte_urls = collect_gpte_urls()
    #other_urls = collect_other_urls()
    
    # Combine all URLs into a single DataFrame
    all_urls = pd.concat([github_urls, gpte_urls], ignore_index=True)
    logger.info(f"Total URLs collected: {len(all_urls)}")

    # Remove duplicates
    all_urls = all_urls.drop_duplicates()
    logger.info(f"URLs after removing duplicates: {len(all_urls)}")
    
    # Clean the DataFrame
    all_urls = clean_dataframe(all_urls)
    
    # Write to RDS
    write_to_rds(all_urls)

    logger.info("URL collection and database update process completed.")

if __name__ == "__main__":
    main()