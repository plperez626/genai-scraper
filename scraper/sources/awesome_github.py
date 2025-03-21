import requests
import pandas as pd
from bs4 import BeautifulSoup
import re
import os
import subprocess
import logging
from urllib.parse import urlparse
from datetime import datetime 

logger = logging.getLogger()

def download_github():
    if not os.path.exists("awesome-generative-ai"):
        logger.info("Cloning GitHub repository...")
        subprocess.run(["git", "clone", "https://github.com/steven2358/awesome-generative-ai.git"])
        logger.info("Repository cloned successfully.")
    else:
        logger.info("Repository already exists. Skipping clone.")

def split_sections(text):
    logger.debug("Splitting sections...")
    sections = re.split(r'##\s*(.+)', text)[1:]
    section_titles = sections[::2]
    section_contents = sections[1::2]
    return section_titles, section_contents

def keep_first_appearance(input_list):
    logger.debug("Deduplicating sections...")
    seen = set()
    unique_list = []
    for item in input_list:
        if item[0] not in seen:
            seen.add(item[0])
            unique_list.append(item)
    return unique_list

def parse_markdown(content):
    logger.debug("Parsing markdown content...")
    pattern = r'\[([^\]]+)\]\(([^\)]+)\) - (.+)'
    matches = re.findall(pattern, content)
    return [(name, url, desc) for name, url, desc in matches]

def refine_url(url):
    parsed_url = urlparse(url)
    return parsed_url.netloc

def scrape_awesome_github():
    logger.info("Starting URL collection process...")
    
    # Download the GitHub repository
    download_github()

    # Read the README.md file
    file_path = './awesome-generative-ai/README.md'
    logger.info(f"Reading file: {file_path}")
    with open(file_path, 'r') as file:
        text = file.read()

    # Split the content into sections
    titles, contents = split_sections(text)

    # Define the sections we're interested in
    selected_sections = ['# Models', '# Chatbots', '# Custom interfaces', '# Search engines', '# Writing assistants', 
                         '# ChatGPT extensions', '# Productivity', '# Meeting assistants', '# Academia', '# Other text generators',
                         '# Coding Assistants', '# Custom assistants', '# Services', '# Graphic design', 'Video', '# Animation',
                         '# Speech', '# Music', 'Other']

    # Filter and deduplicate the sections
    logger.info("Filtering and deduplicating sections...")
    curated_contents = [(titles[i], contents[i]) for i in range(len(titles)) if titles[i] in selected_sections]
    curated_contents = keep_first_appearance(curated_contents)

    # Parse the markdown content and combine into a single list
    logger.info("Parsing markdown and creating list...")
    all_entries = []
    for title, content in curated_contents:
        entries = parse_markdown(content)
        for entry in entries:
            all_entries.append((title.strip('# '),) + entry)

    # Create DataFrame and refine URLs
    df = pd.DataFrame(all_entries, columns=['category', 'website_name', 'website_url', 'website_description'])
    #df['original_url'] = df['website_url']
    df['website_url'] = df['website_url'].apply(refine_url)
    df["scraping_datetime"] = datetime.now()

    logger.info(f"URL collection complete. Total URLs collected: {len(df)}")
    return df

if __name__ == "__main__":
    urls_df = scrape_awesome_github()
    print(len(urls_df))
    print(urls_df)
    # Optionally, you can save the DataFrame to a file
    #urls_df.to_csv('awesome_github_urls.csv', index=False)