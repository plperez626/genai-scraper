import boto3
import csv
from io import StringIO
import pandas as pd
#from logging_config import setup_logging
import sys
import os

#sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up logging
#logger = setup_logging()


# AWS credentials and S3 bucket information
aws_access_key_id = 'AKIA5JNVSYBOTJDL7E2O'
aws_secret_access_key = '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'
bucket_name = 'mydig-aiops'
file_key = 'bapp.csv'

def get_csv_from_s3(bucket_name: str, file_key: str) -> pd.DataFrame:
    """
    Retrieve a CSV file from an S3 bucket and return it as a pandas DataFrame.

    This function uses AWS credentials to access a specified S3 bucket, 
    download a CSV file, and convert it into a pandas DataFrame.

    Parameters:
    -----------
    aws_access_key_id : str
        The AWS access key ID for authentication.
    aws_secret_access_key : str
        The AWS secret access key for authentication.
    bucket_name : str
        The name of the S3 bucket containing the CSV file.
    file_key : str
        The path to the CSV file within the S3 bucket.

    Returns:
    --------
    pd.DataFrame
        A pandas DataFrame containing the data from the CSV file.

    Raises:
    -------
    Exception
        If there's an error in accessing the S3 bucket or reading the CSV file.

    Example:
    --------
    >>> df = get_csv_from_s3('YOUR_ACCESS_KEY_ID', 'YOUR_SECRET_ACCESS_KEY', 
    ...                      'your-bucket-name', 'path/to/your/file.csv')
    >>> print(df.head())
    """
    try:
        #logger.info(f"Attempting to access S3 bucket: {bucket_name}")
        # Create an S3 client with the specific user's credentials
        s3_client = boto3.client(
            's3',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key
        )
        
        #logger.info(f"Downloading file: {file_key}")
        # Get the object from S3
        response = s3_client.get_object(Bucket=bucket_name, Key=file_key)
        
        # Read the CSV content
        csv_content = response['Body'].read().decode('utf-8')
        #logger.info("CSV file successfully downloaded")
        
        # Use StringIO to create a file-like object from the string
        csv_buffer = StringIO(csv_content)
        
        # Read the CSV into a pandas DataFrame
        df = pd.read_csv(csv_buffer)
        #logger.info(f"DataFrame created successfully. Shape: {df.shape}")
        
        return df

    except Exception as e:
        #logger.error(f"An error occurred while retrieving the CSV file from S3: {str(e)}")
        raise

if __name__ == "__main__":
    # Example usage
    try:
        df = get_csv_from_s3(bucket_name=bucket_name,file_key=file_key)
        print(df.head())
        print(f"DataFrame shape: {df.shape}")
        df.to_csv("cda.csv")
    except Exception as e:
        raise
        #logger.error(f"Failed to get CSV from S3: {str(e)}")


# def collect_mydig_aiops_bucket():
#     return bapp.csv

# def solve_application_url():
#     return cda_url.df