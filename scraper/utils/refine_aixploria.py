import pandas as pd
import logging
import boto3
import json
from botocore.exceptions import ClientError

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize Bedrock client
bedrock = boto3.client(service_name='bedrock-runtime')

def get_true_domain_bedrock(url):
    prompt = f"""Given the URL {url}, determine the true domain name it resolves to. 
    If you can't determine the true domain, respond with 'Couldn't determine'.
    Only provide the domain name or 'Couldn't determine', no other text."""

    try:
        body = json.dumps({
            "prompt": prompt,
            "max_tokens_to_sample": 100,
            "temperature": 0.1,
            "top_p": 0.9,
        })

        response = bedrock.invoke_model(
            body=body,
            modelId='anthropic.claude-3-5-sonnet-20240620-v1:0',  # Using Claude v2, adjust if needed
            contentType='application/json'
        )

        response_body = json.loads(response.get('body').read())
        result = response_body.get('completion', '').strip()

        if result and result != "Couldn't determine":
            logger.info(f"Found domain: {result}")
            return result
        else:
            logger.warning(f"Couldn't determine domain for {url}")
            return "Couldn't determine"

    except ClientError as e:
        logger.error(f"Error calling Bedrock for {url}: {str(e)}")
        return "Error: Bedrock API call failed"

def process_url(url):
    return url, get_true_domain_bedrock(url)

def save_csv(df, output_file):
    df.to_csv(output_file, index=False)
    logger.info(f"Results saved to {output_file}")

if __name__ == "__main__":
    # Read the CSV file
    csv_file_path = 'unresolved_aixploria_domains.csv'  # Update this with your actual file path
    logger.info(f"Reading CSV file: {csv_file_path}")
    df = pd.read_csv(csv_file_path)[0:10]

    if 'website_url' not in df.columns:
        logger.error("'website_url' column not found in the DataFrame")
        exit(1)

    # Process URLs
    logger.info("Starting to process URLs")
    results = [process_url(url) for url in df['original_url']]

    # Update DataFrame with results
    df['true_domain'] = [result[1] for result in results]

    # Print the result
    logger.info("Finished processing URLs. Results:")
    print(df[['website_name', 'website_url', 'true_domain']])

    # Save results to CSV
    output_file = 'processed_unresolved_urls.csv'
    save_csv(df, output_file)