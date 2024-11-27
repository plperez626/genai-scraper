import streamlit as st
import pandas as pd
import pymysql
import json
import boto3
from botocore.exceptions import ClientError

# Function to get database secrets
def get_secret():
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
        return json.loads(secret)
    except ClientError as e:
        st.error(f"Couldn't retrieve secret: {e}")
        return None

# Function to connect to the database
def connect_to_rds():
    secret = get_secret()
    if not secret:
        return None

    params = {
        'host': "database-genai.cluster-cdxqsezqlg3w.eu-west-1.rds.amazonaws.com",
        'user': secret['username'],
        'password': secret['password'],
        'database': "genaiwebsites"
    }

    try:
        connection = pymysql.connect(**params)
        return connection
    except pymysql.Error as e:
        st.error(f"Error connecting to RDS: {e}")
        return None

# Function to create whitelist table if not exists
def create_whitelist_table(connection):
    create_table_query = """
    CREATE TABLE IF NOT EXISTS whitelist_urls (
        id INT AUTO_INCREMENT PRIMARY KEY,
        url VARCHAR(300) UNIQUE NOT NULL
    )
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute(create_table_query)
        connection.commit()
    except pymysql.Error as e:
        st.error(f"Error creating whitelist table: {e}")

# Function to add URL to whitelist
def add_to_whitelist(connection, url):
    insert_query = "INSERT IGNORE INTO whitelist_urls (url) VALUES (%s)"
    try:
        with connection.cursor() as cursor:
            cursor.execute(insert_query, (url,))
        connection.commit()
    except pymysql.Error as e:
        st.error(f"Error adding URL to whitelist: {e}")

# Function to remove URL from whitelist
def remove_from_whitelist(connection, url):
    delete_query = "DELETE FROM whitelist_urls WHERE url = %s"
    try:
        with connection.cursor() as cursor:
            cursor.execute(delete_query, (url,))
        connection.commit()
    except pymysql.Error as e:
        st.error(f"Error removing URL from whitelist: {e}")

# Function to get whitelisted URLs
def get_whitelist(connection):
    query = "SELECT url FROM whitelist_urls"
    try:
        return pd.read_sql(query, connection)['url'].tolist()
    except pymysql.Error as e:
        st.error(f"Error fetching whitelist: {e}")
        return []

# Function to query the gen_ai_websites table
def query_gen_ai_websites(connection, whitelist):
    placeholders = ', '.join(['%s'] * len(whitelist))
    query = f"""
    SELECT * FROM gen_ai_websites
    WHERE website_link NOT IN ({placeholders or 'NULL'})
    """
    try:
        return pd.read_sql(query, connection, params=whitelist)
    except pymysql.Error as e:
        st.error(f"Error querying database: {e}")
        return pd.DataFrame()

# Function to convert dataframe to CSV
def convert_df_to_csv(df):
    return df.to_csv(index=False).encode('utf-8')

# Streamlit UI
st.title("Gen AI Websites Manager")

connection = connect_to_rds()
if connection:
    create_whitelist_table(connection)

    tab1, tab2 = st.tabs(["Whitelist Manager", "Gen AI Websites Table"])

    with tab1:
        st.header("Whitelist Manager")
        
        # Input for new URL
        new_url = st.text_input("Enter URL to whitelist")
        if st.button("Add to Whitelist"):
            if new_url:
                add_to_whitelist(connection, new_url)
                st.success(f"Added {new_url} to whitelist")
            else:
                st.warning("Please enter a URL")
        
        # Display current whitelist
        st.subheader("Current Whitelist")
        whitelist = get_whitelist(connection)
        if whitelist:
            for url in whitelist:
                col1, col2 = st.columns([3, 1])
                col1.write(url)
                if col2.button("Remove", key=f"remove_{url}"):
                    remove_from_whitelist(connection, url)
                    st.experimental_rerun()
        else:
            st.write("No URLs in whitelist")

    with tab2:
        st.header("Gen AI Websites Table")
        
        # Query the database
        whitelist = get_whitelist(connection)
        df = query_gen_ai_websites(connection, whitelist)

        # Display the data
        if not df.empty:
            st.dataframe(df)
            
            # Add download button
            csv = convert_df_to_csv(df)
            st.download_button(
                label="Download data as CSV",
                data=csv,
                file_name='gen_ai_websites.csv',
                mime='text/csv',
            )
        else:
            st.write("No data available in the gen_ai_websites table (or all entries are whitelisted).")

    # Close the connection
    connection.close()
else:
    st.error("Failed to connect to the database.")