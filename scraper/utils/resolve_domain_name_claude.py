import pandas as pd
import boto3
import json
import logging
import re

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize the Bedrock clients
bedrock = boto3.client('bedrock')
bedrock_runtime = boto3.client('bedrock-runtime')

def get_domain_and_confidence(row):
    website_name = row['website_name']
    original_url = row['website_url']
    
    # Remove aixploria.com from the URL
    cleaned_url = re.sub(r'https?://(?:www\.)?aixploria\.com/', '', original_url)
    
    logger.info(f"Processing website: {website_name}")

    prompt = f"""Given the website information:
    Name: {website_name}
    URL: {cleaned_url}
    Category: {row['category']}
    Description: {row['description']}

    Please provide:
    1. The most likely true domain name for this website based ONLY on the given information.
    2. Your confidence level in this guess on a scale from 0 (low confidence) to 1 (high certainty).

    If you can't determine a domain with certainty, use "unknown" as the domain name.

    Format your response as a JSON object with keys "domain" and "confidence".
    """

    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 500,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.1
    })

    try:
        logger.info(f"Calling Bedrock for website: {website_name}")
        response = bedrock_runtime.invoke_model(
            modelId='anthropic.claude-3-sonnet-20240229-v1:0',
            contentType='application/json',
            accept='application/json',
            body=body
        )

        response_body = json.loads(response['body'].read())
        result_text = response_body['content'][0]['text']
        
        result = json.loads(result_text)
        domain = result.get('domain', '').lower()
        confidence = result.get('confidence', 0)

        if domain and domain != "unknown":
            logger.info(f"Successfully processed website: {website_name}. Found domain: {domain}, Confidence: {confidence}")
        else:
            logger.warning(f"No definitive domain found for website: {website_name}")
        
        return domain, confidence
    except Exception as e:
        logger.error(f"Error processing website {website_name}: {str(e)}")
        return "processing_failed", 0

if __name__=="__main__":
    # List available models
    available_models = bedrock.list_foundation_models()
    for model in available_models['modelSummaries']:
        logger.info(f"Model ID: {model['modelId']}")

    # Load your DataFrame
    df = pd.read_csv('aixploria_generative_ai_websites_deduplicated.csv')
    total_rows = len(df)
    logger.info(f"Loaded DataFrame with {total_rows} rows")

    # Initialize new columns
    df['resolved_domain_name'] = ''
    df['guess_confidence_level'] = 0.0

    # Apply the function to each row with progress logging
    logger.info("Starting to process websites")
    for index, row in df.iterrows():
        domain, confidence = get_domain_and_confidence(row)
        df.at[index, 'resolved_domain_name'] = domain
        df.at[index, 'guess_confidence_level'] = confidence
        
        # Log progress
        progress = (index + 1) / total_rows * 100
        logger.info(f"Progress: {progress:.2f}% ({index + 1}/{total_rows})")

    # Save the updated DataFrame
    df.to_csv('output_file_with_domains.csv', index=False)
    logger.info("Processing complete. Results saved to 'output_file_with_domains.csv'")

    # Calculate statistics
    found_domains = df[df['resolved_domain_name'] != 'unknown']
    not_found_domains = df[df['resolved_domain_name'] == 'unknown']
    
    found_count = len(found_domains)
    not_found_count = len(not_found_domains)
    found_percentage = (found_count / total_rows) * 100
    not_found_percentage = (not_found_count / total_rows) * 100

    confidence_min = df['guess_confidence_level'].min()
    confidence_avg = df['guess_confidence_level'].mean()
    confidence_max = df['guess_confidence_level'].max()

    # Log statistics
    logger.info("\n--- Statistics ---")
    logger.info(f"Total websites processed: {total_rows}")
    logger.info(f"Found domains: {found_count} ({found_percentage:.2f}%)")
    logger.info(f"Not found domains: {not_found_count} ({not_found_percentage:.2f}%)")
    logger.info(f"Confidence levels:")
    logger.info(f"  Minimum: {confidence_min:.2f}")
    logger.info(f"  Average: {confidence_avg:.2f}")
    logger.info(f"  Maximum: {confidence_max:.2f}")

    # Optional: You can also save these statistics to a separate file
    with open('domain_resolution_stats.txt', 'w') as f:
        f.write(f"Total websites processed: {total_rows}\n")
        f.write(f"Found domains: {found_count} ({found_percentage:.2f}%)\n")
        f.write(f"Not found domains: {not_found_count} ({not_found_percentage:.2f}%)\n")
        f.write(f"Confidence levels:\n")
        f.write(f"  Minimum: {confidence_min:.2f}\n")
        f.write(f"  Average: {confidence_avg:.2f}\n")
        f.write(f"  Maximum: {confidence_max:.2f}\n")

    logger.info("Statistics saved to 'domain_resolution_stats.txt'")