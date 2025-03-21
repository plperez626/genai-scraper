from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time
import pandas as pd
import logging
import requests
import re
import urllib3

# Suppress InsecureRequestWarning
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configure logging to ignore Selenium warnings
logging.getLogger('selenium').setLevel(logging.ERROR)

def get_categories():
    url = "https://www.aixploria.com/en/categories-ai/"
    html_content = requests.get(url=url, verify=False).content

    soup = BeautifulSoup(html_content, 'html.parser')
    all_links = soup.find_all('a')

    category_names = set()
    pattern = re.compile(r'https://www\.aixploria\.com/en/category/([^/]+)/')

    for link in all_links:
        href = link.get('href')
        if href:
            match = pattern.search(href)
            if match:
                category_names.add(match.group(1))

    if category_names:
        print("Category names found:")
        for name in sorted(category_names):
            print(name)
        return list(category_names)
    else:
        print("No category names found.")
        return []

def scrape_category(category):
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--log-level=3")

    driver = webdriver.Chrome(options=chrome_options)
    
    page = 1
    all_items = []
    last_page_items = set()
    duplicate_count = 0
    max_duplicate_pages = 3
    
    while True:
        url = f"https://www.aixploria.com/en/category/{category}/"
        if page > 1:
            url += f"page/{page}/"
        
        print(f"Scraping URL: {url}")
        driver.get(url)

        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CLASS_NAME, "post-item"))
            )
        except Exception as e:
            print(f"No more pages found for category {category}")
            break

        html_content = driver.page_source
        soup = BeautifulSoup(html_content, 'html.parser')

        items = soup.find_all('div', class_='post-item')
        
        if not items:
            print(f"No items found on page {page}. Ending scraping for this category.")
            break

        print(f"Found {len(items)} items on page {page}")

        current_page_items = set()
        for item in items:
            try:
                website_name = item.find('span', class_='post-title').text.strip()
                website_url = item.find('a', class_='visit-site-button4')['href']
                website_description = item.find('p', class_='post-excerpt')['data-title']
                category_tag = item.find('a', class_='tag-category-dk').text.strip()
                upvotes = item.find('span', class_='numbers-upvote').text.strip()

                item_data = {
                    'Website Name': website_name,
                    'Website URL': website_url,
                    'Category': category_tag,
                    'Description': website_description,
                    'Upvotes': upvotes
                }
                all_items.append(item_data)
                current_page_items.add(website_url)
            except Exception as e:
                print(f"Error extracting data from item: {e}")

        if current_page_items == last_page_items:
            duplicate_count += 1
            if duplicate_count >= max_duplicate_pages:
                print(f"Detected {max_duplicate_pages} consecutive duplicate pages. Ending scraping for this category.")
                break
        else:
            duplicate_count = 0
            last_page_items = current_page_items

        page += 1
        time.sleep(2)

    driver.quit()
    return all_items

def scrape_top_100_AI():
    return True

def scrape_best_discord_AI():
    # URL of the webpage
    url = "https://www.aixploria.com/liste-meilleurs-serveurs-discord-ia/"

    # Send a GET request to the URL
    response = requests.get(url, verify=False)

    # Parse the HTML content
    soup = BeautifulSoup(response.content, 'html.parser')

    # Find the table containing the Discord server information
    table = soup.find('table', class_='tablegene')

    # Lists to store the extracted data
    names = []
    urls = []
    descriptions = []

    # Extract data from each row
    for row in table.find_all('tr')[1:]:  # Skip the header row
        columns = row.find_all('td')
        
        if len(columns) >= 6:  # Ensure the row has enough columns
            # Extract server name
            name = columns[1].find('a', class_='linktitledisc').text.strip()
            names.append(name)
            
            # Extract server URL
            url = columns[2].find('a', class_='linkmain')['href']
            urls.append(url)
            
            # Extract description
            description = columns[5].find('p', class_='memb2').text.strip()
            descriptions.append(description)

    # Create a DataFrame
    df = pd.DataFrame({
        'Name': names,
        'URL': urls,
        'Description': descriptions
    })

    # Display the first few rows of the DataFrame
    print(df.head())

    return df

    # Save the DataFrame to a CSV file (optional)
    #df.to_csv('discord_servers.csv', index=False)

def scrape_GPT_tools():
    return True



if __name__ == "__main__":
    print(len(get_categories()))
    # df = pd.read_csv("aixploria_generative_ai_websites.csv")
    # df_deduplicated = df.drop_duplicates(["website_name"]).reset_index()
    # df_deduplicated.to_csv("aixploria_generative_ai_websites_deduplicated.csv")

    # Get categories
    categories = get_categories()

    # Scrape all categories
    all_data = []
    for category in categories:
        print(f"Scraping category: {category}")
        category_data = scrape_category(category)
        all_data.extend(category_data)
        print(f"Scraped {len(category_data)} items from category: {category}")

    # Create a pandas DataFrame
    df = pd.DataFrame(all_data)

    # Save the DataFrame to a CSV file
    output_file = 'aixploria_generative_ai_websites.csv'
    df.to_csv(output_file, index=False, encoding='utf-8')

    print(f"Data saved to {output_file}")
    print(f"Total items scraped: {len(df)}")
    print(df.head())