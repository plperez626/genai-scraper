import pymysql
import logging
import json
import pandas as pd
import boto3
from botocore.exceptions import ClientError

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_secret():
    logger.info("Retrieving secret from AWS Secrets Manager")
    secret_name = "rds!cluster-9836cd98-5611-4ab2-8438-304834d33a0c"
    region_name = "eu-west-1"

    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=region_name
    )

    try:
        get_secret_value_response = client.get_secret_value(
            SecretId=secret_name
        )
        secret = get_secret_value_response['SecretString']
        logger.info("Secret retrieved successfully")
        return json.loads(secret)
    except ClientError as e:
        logger.error(f"Couldn't retrieve secret: {e}")
        raise

def get_db_connection_params():
    logger.info("Getting database connection parameters")
    secret = get_secret()
    
    params = {
        'host': "database-genai.cluster-cdxqsezqlg3w.eu-west-1.rds.amazonaws.com",
        'user': secret['username'],
        'password': secret['password'],
        'database': "genaiwebsites"
    }
    logger.info(f"Connection parameters prepared for host: {params['host']}, database: {params['database']}")
    return params

def connect_to_rds():
    logger.info("Attempting to connect to RDS")
    params = get_db_connection_params()
    try:
        connection = pymysql.connect(**params)
        logger.info("Connected to RDS successfully")
        return connection
    except pymysql.Error as e:
        logger.error(f"Error connecting to RDS: {e}")
        return None

def create_table_if_not_exists(connection):
    logger.info("Checking if table 'gen_ai_websites' exists, creating if not")
    create_table_query = """
    CREATE TABLE IF NOT EXISTS gen_ai_websites(
        website_id INT(11) NOT NULL AUTO_INCREMENT,
        website_name VARCHAR(255),
        website_link VARCHAR(300) NOT NULL,
        website_description TEXT,
        votes INT(11) NOT NULL DEFAULT 0,
        CONSTRAINT website_link UNIQUE(website_link),
        PRIMARY KEY (website_id)
    ) ENGINE=InnoDB;
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute(create_table_query)
            connection.commit()
        logger.info("Table 'gen_ai_websites' created or already exists")
    except pymysql.Error as e:
        logger.error(f"Error creating table: {e}")

def describe_table(connection):
    logger.info("Describing table 'gen_ai_websites'")
    describe_query = "DESCRIBE gen_ai_websites;"
    try:
        with connection.cursor() as cursor:
            cursor.execute(describe_query)
            result = cursor.fetchall()
            for row in result:
                logger.info(f"Column: {row[0]}, Type: {row[1]}, Null: {row[2]}, Key: {row[3]}, Default: {row[4]}, Extra: {row[5]}")
    except pymysql.Error as e:
        logger.error(f"Error describing table: {e}")

def alter_table_allow_null(connection):
    logger.info("Altering table to allow NULL for website_name")
    alter_query = "ALTER TABLE gen_ai_websites MODIFY COLUMN website_name VARCHAR(255);"
    try:
        with connection.cursor() as cursor:
            cursor.execute(alter_query)
            connection.commit()
        logger.info("Table altered successfully")
    except pymysql.Error as e:
        logger.error(f"Error altering table: {e}")

def insert_websites(connection, urls_df):
    logger.info(f"Attempting to insert {len(urls_df)} websites into the database")
    insert_query = """
    INSERT INTO gen_ai_websites (website_name, website_link, website_description, votes)
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE 
        website_name = COALESCE(VALUES(website_name), website_name),
        website_description = COALESCE(VALUES(website_description), website_description),
        votes = votes
    """
    try:
        with connection.cursor() as cursor:
            for _, row in urls_df.iterrows():
                if pd.isnull(row['website_link']):
                    logger.warning(f"Skipping row due to NULL website_link: {row}")
                    continue
                
                website_name = row['website_name'] if not pd.isna(row['website_name']) else None
                website_link = row['website_link']
                website_description = row['website_description'] if not pd.isna(row['website_description']) else None
                
                cursor.execute(insert_query, (website_name, website_link, website_description, 0))
                logger.debug(f"Inserted/Updated website: {website_link}")
            connection.commit()
        logger.info(f"Successfully inserted/updated websites in the database")
    except pymysql.Error as e:
        logger.error(f"Error inserting websites: {e}")
        logger.error(f"Last row attempted: {row}")

def write_to_rds(urls_df):
    logger.info("Starting write_to_rds process")
    connection = connect_to_rds()
    if connection:
        create_table_if_not_exists(connection)
        alter_table_allow_null(connection)
        describe_table(connection)
        insert_websites(connection, urls_df)
        connection.close()
        logger.info("RDS connection closed")
    else:
        logger.error("Failed to connect to RDS")
    logger.info("write_to_rds process completed")

if __name__ == "__main__":
    logger.info("Script started")
    # For testing purposes
    test_df = pd.DataFrame({
        'website_name': ['Example 1', 'Example 2', 'Example 3'],
        'website_link': ['https://example1.com', 'https://example2.com', 'https://example3.com'],
        'website_description': ['Description 1', 'Description 2', 'Description 3']
    })
    logger.info(f"Test DataFrame created with {len(test_df)} websites")
    write_to_rds(test_df)
    logger.info("Script completed")