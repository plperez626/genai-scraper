import pandas as pd
import boto3
import json

def guess_dns_names(csv_file):
    # Read the CSV file
    df = pd.read_csv(csv_file)[:10]

    # Initialize Bedrock client
    bedrock = boto3.client('bedrock-runtime')

    results = []

    for _, row in df.iterrows():
        app_name = row['short_description']
        app_description = row['application_category']

        # Prepare the prompt for Claude with proper format
        prompt = f"""Human: Given the application name "{app_name}" and description "{app_description}", 
        what is the most likely DNS name (domain) for this application? 
        Also, provide a confidence level (low, medium, high) for your guess. 
        Return your answer in JSON format with keys 'dns' and 'confidence'.

        Assistant:"""

        # Call Claude model
        response = bedrock.invoke_model(
            modelId="anthropic.claude-3-sonnet-20240229-v1:0",
            contentType="application/json",
            accept="application/json",
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 500,
                "temperature": 0.5,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            })
        )

        # Parse the response
        response_body = json.loads(response['body'].read())
        try:
            # Extract the content from the message
            claude_text = response_body['content'][0]['text']
            # Parse the JSON from the response text
            claude_response = json.loads(claude_text)
        except (KeyError, json.JSONDecodeError):
            # Handle potential parsing errors
            claude_response = {
                'dns': f"{app_name.lower().replace(' ', '')}.com",
                'confidence': 'low'
            }

        results.append({
            'application_name': app_name,
            'application_description': app_description,
            'likely_dns': claude_response['dns'],
            'confidence': claude_response['confidence']
        })

    # Create a new DataFrame from the results
    result_df = pd.DataFrame(results)

    return result_df

# Example usage
csv_file_path = '2025-03-04T10-38_bapp.csv'
result_dataframe = guess_dns_names(csv_file_path)
result_dataframe.to_csv("bapp_resolved_dns.csv")
print(result_dataframe)