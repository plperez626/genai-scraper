import pandas as pd
import re
import os
import subprocess
import logging
import requests
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings
import time
from requests.exceptions import RequestException
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Suppress only the single warning from urllib3 needed.
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

def download_github():
    logger.info("Cloning GitHub repository...")
    subprocess.run(["git", "clone", "https://github.com/ai-collection/ai-collection.git"])
    logger.info("Repository cloned successfully.")

def get_final_url(url, max_retries=3, initial_timeout=10):
    original_url = url
    for attempt in range(max_retries):
        try:
            response = requests.get(url, allow_redirects=True, timeout=initial_timeout*(attempt+1), verify=False)
            final_url = response.url
            parsed_url = urlparse(final_url)
            return parsed_url.netloc, original_url  # Return only the domain name
        except RequestException as e:
            logger.warning(f"Attempt {attempt + 1} failed for URL {url}: {str(e)}")
            if attempt == max_retries - 1:
                logger.error(f"All attempts failed for URL {url}")
                return urlparse(url).netloc, original_url  # Return the domain of the original URL if all attempts fail
        time.sleep(2 ** attempt)  # Exponential backoff

def parse_markdown(content):
    logger.debug("Parsing markdown content...")
    websites = []
    
    categories = re.split(r'^## ', content, flags=re.MULTILINE)[1:]
    
    for category in categories:
        category_lines = category.split('\n')
        category_name = category_lines[0].strip()
        
        if category_name == "Index":
            continue
        
        website_blocks = re.findall(r'### (.+?)\n(.*?)(?=\n### |\Z)', category, re.DOTALL)
        
        for website_name, website_content in website_blocks:
            url_match = re.search(r'\[Visit\]\((https?://[^\)]+)\)', website_content)
            url = url_match.group(1) if url_match else ''
            
            description_match = re.search(r'\[Visit\].*?\n\n(.*?)\n\n\[More Information', website_content, re.DOTALL)
            description = description_match.group(1).strip() if description_match else ''
            
            websites.append({
                'category': category_name,
                'website_name': website_name.strip(),
                'website_url': url,
                'website_description': description,
                'scraping_datetime': datetime.now()
            })

    return websites

def scrape_ai_collection_github():
    logger.info("Starting URL collection process...")
    
    download_github()

    file_path = './ai-collection/README.md'
    logger.info(f"Reading file: {file_path}")
    with open(file_path, 'r', encoding='utf-8') as file:
        text = file.read()

    logger.info("Parsing markdown...")
    websites = parse_markdown(text)

    logger.info("Fetching final URLs...")
    with ThreadPoolExecutor(max_workers=10) as executor:
        future_to_url = {executor.submit(get_final_url, website['website_url']): website for website in websites}
        for future in as_completed(future_to_url):
            website = future_to_url[future]
            try:
                final_domain, original_url = future.result()
                website['website_url'] = final_domain
                #website['original_url'] = original_url
            except Exception as exc:
                logger.error(f"{website['website_name']}: {str(exc)}")

    df = pd.DataFrame(websites)
    # Removing duplicated
    df.drop_duplicates(["website_url"],inplace=True)
    logger.info(f"URL collection complete. Total URLs collected: {len(df)}")
    return df

if __name__ == "__main__":
    logger.warning("SSL verification is disabled. Use this script at your own risk.")
    urls_df = scrape_ai_collection_github()
    print(len(urls_df))
    print(urls_df)
    # Optionally, you can save the DataFrame to a file
    #urls_df.to_csv('urls_from_ai_collection.csv', index=False)