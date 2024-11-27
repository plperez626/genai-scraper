import pymysql
import logging
import json
import pandas as pd
import boto3
from botocore.exceptions import ClientError
from tabulate import tabulate
from rds_writer import connect_to_rds

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ... [keep all the previous functions as they are] ...

def query_and_print_table(connection):
    logger.info("Querying and printing the gen_ai_websites table")
    query = "SELECT * FROM gen_ai_websites LIMIT 100;"  # Limiting to 100 rows for readability
    try:
        with connection.cursor() as cursor:
            cursor.execute(query)
            result = cursor.fetchall()
            
            if not result:
                logger.info("The gen_ai_websites table is empty.")
                return
            
            # Get column names
            columns = [i[0] for i in cursor.description]
            
            # Convert to DataFrame for easy formatting
            df = pd.DataFrame(result, columns=columns)
            
            # Print the table
            print(tabulate(df, headers='keys', tablefmt='psql', showindex=False))
            
            logger.info(f"Total rows in gen_ai_websites: {len(result)}")
    except pymysql.Error as e:
        logger.error(f"Error querying table: {e}")

if __name__ == "__main__":
    logger.info("Script started")
    connection = connect_to_rds()
    if connection:
        query_and_print_table(connection)
        connection.close()
        logger.info("RDS connection closed")
    else:
        logger.error("Failed to connect to RDS")
    logger.info("Script completed")