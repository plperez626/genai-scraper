import pandas as pd
import requests
from urllib.parse import urlparse
import warnings
import concurrent.futures
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import time
import logging
from tqdm import tqdm
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from db.connection import get_db_session
from db.models import is_blocked_by_zscaler as BlockedByZscaler

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Suppress InsecureRequestWarning
warnings.filterwarnings('ignore', category=requests.packages.urllib3.exceptions.InsecureRequestWarning)

def create_session():
    session = requests.Session()
    retries = Retry(total=3, backoff_factor=0.1, status_forcelist=[500, 502, 503, 504, 429])
    adapter = HTTPAdapter(max_retries=retries)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

def check_url(url, session):
    if not urlparse(url).scheme:
        url = 'https://' + url

    try:
        logger.info(f"Checking URL: {url}")
        response = session.get(url, allow_redirects=False, timeout=10, verify=False)
        is_blocked = "Internet Security by Zscaler" in response.text and "Sorry, you don't have permission to visit this site." in response.text
        status = "Blocked" if is_blocked else "Unblocked"
        logger.info(f"URL {url} status: {status}")
        return url, status
    except Exception as e:
        error_type = type(e).__name__
        logger.error(f"Error checking {url}: {error_type} - {str(e)}")
        return url, f"Error: {error_type}"

def check_blocked_urls(df, max_workers=10, requests_per_second=5):
    urls = df['website_url'].dropna().tolist()
    results = {}
    session = create_session()

    def process_url(url):
        try:
            _, status = check_url(url, session)
            return url, status
        except Exception as e:
            logger.error(f"Unexpected error processing {url}: {type(e).__name__} - {str(e)}")
            return url, f"Error: Unexpected {type(e).__name__}"

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {executor.submit(process_url, url): url for url in urls}
        for future in tqdm(concurrent.futures.as_completed(future_to_url), total=len(urls), desc="Processing URLs"):
            url, status = future.result()
            results[url] = status
            time.sleep(1 / requests_per_second)  # Rate limiting
            time.sleep(0.1)  # Additional 100ms delay between requests

    # Ensure all URLs in the DataFrame get a result
    df['blocked_by_zscaler'] = df['website_url'].apply(lambda x: results.get(x, "Error: URL not processed"))
    return df


def check_and_update_blocked_status(session: Session, check_blocked_urls_func):
    # Get all websites from the database
    websites = session.query(BlockedByZscaler).all()
    
    # Create a DataFrame from the websites
    df = pd.DataFrame([
        {
            'website_id': website.website_id,
            'website_url': website.website_url,
            'scraping_datetime': website.scraping_datetime,
            'zscaler_blocked_datetime': website.zscaler_blocked_datetime
        } for website in websites
    ])
    
    # Check which URLs are currently blocked
    df = check_blocked_urls_func(df)
    
    # Get the current timestamp
    current_time = datetime.now()
    
    # Update the database based on the results
    for _, row in df.iterrows():
        website = session.query(BlockedByZscaler).filter_by(website_id=row['website_id']).first()
        
        if row['blocked_by_zscaler'] == "Blocked":
            if website.zscaler_blocked_datetime is None:
                # Website is newly blocked
                website.zscaler_blocked_datetime = current_time
                logger.info(f"Website {website.website_url} is newly blocked.")
        elif row['blocked_by_zscaler'] == "Unblocked":
            if website.zscaler_blocked_datetime is not None:
                # Website was previously blocked but is now unblocked
                website.zscaler_blocked_datetime = None
                logger.info(f"Website {website.website_url} is now unblocked.")
        else:
            # There was an error checking this website
            logger.error(f"Error checking website {website.website_url}: {row['blocked_by_zscaler']}")
    
    # Commit the changes to the database
    session.commit()
    
    # Log summary
    blocked_count = session.query(BlockedByZscaler).filter(BlockedByZscaler.zscaler_blocked_datetime.isnot(None)).count()
    total_count = session.query(BlockedByZscaler).count()
    logger.info(f"Total websites: {total_count}")
    logger.info(f"Blocked websites: {blocked_count}")
    logger.info(f"Unblocked websites: {total_count - blocked_count}")


# if __name__ == "__main__":
#     # Read the CSV file
#     input_file = "urls_list_with_genai_taaft.xlsx"
#     logger.info(f"Reading input file: {input_file}")
#     df = pd.read_excel(input_file)  # Limit to first 100 rows for testing

#     # Check the URLs and add the new column
#     start_time = time.time()
#     df = check_blocked_urls(df)
#     end_time = time.time()

#     logger.info(f"Total time taken: {end_time - start_time:.2f} seconds")

#     # Display the results
#     print(df.head())

#     # Get summaries of blocked and unblocked URLs
#     blocked_urls = df[df['blocked_by_zscaler'] == "Blocked"]['website_url'].tolist()
#     unblocked_urls = df[df['blocked_by_zscaler'] == "Unblocked"]['website_url'].tolist()
#     error_urls = df[df['blocked_by_zscaler'].astype(str).str.startswith('Error')]['website_url'].tolist()

#     logger.info(f"Blocked URLs: {len(blocked_urls)}")
#     logger.info(f"Unblocked URLs: {len(unblocked_urls)}")
#     logger.info(f"URLs with errors: {len(error_urls)}")

#     # Save the results to a new CSV file
#     output_file = "urls_list_checked.xlsx"
#     df.to_excel(output_file, index=False)
#     logger.info(f"Results saved to {output_file}")

#     # Print some example URLs from each category
#     logger.info("\nExample Blocked URLs:")
#     for url in blocked_urls[:5]:
#         print(url)

#     logger.info("\nExample Unblocked URLs:")
#     for url in unblocked_urls[:5]:
#         print(url)

#     logger.info("\nExample Error URLs:")
#     for url in error_urls[:5]:
#         print(url)

#     # Print value counts of blocked_by_zscaler column
#     logger.info("\nValue counts of blocked_by_zscaler column:")
#     print(df['blocked_by_zscaler'].value_counts())

if __name__ == "__main__":
    # Use the get_db_session as a context manager
    with get_db_session() as session:
        # Run the function
        check_and_update_blocked_status(session, check_blocked_urls)

    # The session will be automatically closed when exiting the 'with' block