import pandas as pd
import time
import logging
from urllib.parse import urlparse
import os
import backoff
from openai import AzureOpenAI

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Azure OpenAI Service configuration
AZURE_OPENAI_ENDPOINT = "https://ai-mlopsppe822025154843.services.ai.azure.com"
AZURE_OPENAI_KEY = "d68f6197135148fdb5deb5c65f14b7ab"
AZURE_DEPLOYMENT_NAME = "gpt-4o-test"

# Initialize Azure OpenAI client
client = AzureOpenAI(
    api_key=AZURE_OPENAI_KEY,
    api_version="2023-05-15",
    azure_endpoint=AZURE_OPENAI_ENDPOINT
)

@backoff.on_exception(backoff.expo, Exception, max_tries=5)
def make_azure_openai_request(messages):
    return client.chat.completions.create(
        model=AZURE_DEPLOYMENT_NAME,
        messages=messages
    )

def extract_domain_from_url(url):
    try:
        domain = urlparse(url).netloc
        return domain if domain else url
    except:
        return url

def ask_ai_for_domain(url, name, description, category):
    try:
        logging.info(f"Asking AI for domain of URL: {url} (Name: {name})")
        messages = [
            {"role": "system", "content": "You are a helpful assistant that resolves domain names."},
            {"role": "user", "content": f"What is the likely true domain name for this website:\nURL: {url}\nName: {name}\nDescription: {description}\nCategory: {category}\nPlease respond with only the domain name, nothing else."}
        ]
        response = make_azure_openai_request(messages)
        if response.choices and response.choices[0].message and response.choices[0].message.content:
            suggested_domain = response.choices[0].message.content.strip()
            logging.info(f"AI suggestion for {url} ({name}): {suggested_domain}")
            return suggested_domain
        else:
            logging.warning(f"Empty or unexpected response for {url} ({name})")
            return extract_domain_from_url(url)
    except Exception as e:
        error_msg = f"AI Error: {str(e)}"
        logging.error(f"Failed to get AI suggestion for {url} ({name}): {error_msg}")
        return extract_domain_from_url(url)

# Load your DataFrame
logging.info("Loading DataFrame...")
df = pd.read_csv('aixploria_generative_ai_websites_deduplicated.csv')
logging.info(f"Loaded DataFrame with {len(df)} rows")

# Add a new column for the true domain
df['true_domain'] = ''

# Iterate through the URLs and resolve them
logging.info("Starting domain resolution process...")
for index, row in df.iterrows():
    try:
        url = row['website_url']
        name = row['website_name']
        description = row['website_description'] if 'website_description' in row else ''
        category = row['category'] if 'category' in row else ''
        
        logging.info(f"Processing row {index + 1}/{len(df)}: {url} ({name})")
        
        suggested_domain = ask_ai_for_domain(url, name, description, category)
        df.at[index, 'true_domain'] = suggested_domain
        
        # Add a small delay to avoid overwhelming the API
        time.sleep(1)
    except Exception as e:
        logging.error(f"Error processing row {index}: {str(e)}")
        df.at[index, 'true_domain'] = extract_domain_from_url(row['website_url'])
        continue

# Save the updated DataFrame
logging.info("Saving updated DataFrame...")
df.to_csv('aixploria_resolved_domain_names_with_azure_openai.csv', index=False)

logging.info("Domain resolution complete. Results saved to 'aixploria_resolved_domain_names_with_azure_openai.csv'")