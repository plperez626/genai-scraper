import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from db.operations import query_and_print_table
import pandas as pd
from datetime import datetime
from whitelist.collect_cda import get_csv_from_s3
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go


st.title("SentinAL")
st.header("Block access to Generative AI websites")
st.info("""Generative AI (GenAI) applications take user textual input (including documents) to generate artificial content like text or images.
There is a risk of AL confidential information or employee personal information being collected by unknown and potentially malicious people.
GenAI applications accessible through internet should be blocked by AL network (Zscaler).
Only GenAI applications like Google Gemini validated by AL should be opened for secure usage.""")

genai_df = query_and_print_table("gen_ai_websites")

tab1, tab2, tab3 = st.tabs(["Scraper","Whitelist","Network blocker"])

with tab1:
    st.info("Internet is constantly scraped to identify new GenAI applications")
    st.metric("GenAI websites identified on internet",value=len(genai_df))

    st.info("You can expand the table. You can search for a specific website. You can also export the table")
    st.dataframe(genai_df,hide_index=True, column_order=["website_name","website_url","website_description","scraping_datetime"])

    genai_overday_df = genai_df
    genai_overday_df["scrapping_day"] = genai_overday_df["scraping_datetime"].dt.date
    genai_scraped_by_day = genai_overday_df.groupby(["scrapping_day"]).website_url.count()
    st.subheader("GenAI websites caught over time")
    st.bar_chart(data=genai_scraped_by_day[2:], color="#ffaa0088")


with tab2:
    st.info("AirLiquide applications should not be blocked while Network Team blocks GenAI websites.")
    bucket_name = 'mydig-aiops'
    file_key = 'bapp.csv'
    cda_df = get_csv_from_s3(bucket_name,file_key)
    cda_df = cda_df[["name","short_description","application_category"]]
    #st.metric("Number of CDA",value=len(cda_df))
    st.dataframe(cda_df, hide_index=True)

with tab3:
    st.info("Zscaler operates network blockage")

    genai_blocked_or_not_df=query_and_print_table("genai_blocked_or_not")
 
    genai_blocked_or_not = genai_blocked_or_not_df["zscaler_blocked_datetime"].isna().value_counts()
    genai_blocked_or_not.rename(index={False:"blocked",True:"unblocked"}, inplace=True)
    # Pie chart using Plotly
    labels = genai_blocked_or_not.index
    sizes = genai_blocked_or_not.values
    colors = ['orange' if label == 'unblocked' else 'green' for label in labels]
    fig1 = go.Figure(data=[go.Pie(labels=labels, values=sizes, hole=.3)])
    fig1.update_traces(marker_colors=colors)
    fig1.update_layout(title_text="Distribution of Blocked vs Unblocked GenAI Websites")
    st.plotly_chart(fig1)

    
    # Convert datetime columns to datetime type
    genai_blocked_or_not_df['scraping_datetime'] = pd.to_datetime(genai_blocked_or_not_df['scraping_datetime'])
    genai_blocked_or_not_df['zscaler_blocked_datetime'] = pd.to_datetime(genai_blocked_or_not_df['zscaler_blocked_datetime'])
    # Set the end date to today
    end_date = datetime.now()
    # Create a date range from the earliest date to the end date
    start_date = genai_blocked_or_not_df['scraping_datetime'].min().date()
    date_range = pd.date_range(start=start_date, end=end_date)
    # Initialize lists to store daily counts
    cumulative_unblocked = []
    cumulative_blocked = []
    # Calculate cumulative counts for each day
    for date in date_range:
        # Count scraped websites up to this date
        scraped_count = genai_blocked_or_not_df[genai_blocked_or_not_df['scraping_datetime'].dt.date <= date.date()].shape[0]
        # Count blocked websites up to this date
        blocked_count = genai_blocked_or_not_df[(genai_blocked_or_not_df['zscaler_blocked_datetime'].dt.date <= date.date()) & (genai_blocked_or_not_df['zscaler_blocked_datetime'].notna())].shape[0]
        # Calculate unblocked count
        unblocked_count = scraped_count - blocked_count
        cumulative_unblocked.append(unblocked_count)
        cumulative_blocked.append(blocked_count)
    # Create the plot using Plotly
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=date_range, y=cumulative_unblocked, mode='lines', name='Cumulative Unblocked',line=dict(color='orange', width=2)))
    fig2.add_trace(go.Scatter(x=date_range, y=cumulative_blocked, mode='lines', name='Cumulative Blocked',line=dict(color='green', width=2)))
    fig2.update_layout(
        title='Cumulative GenAI Websites Scraped (Unblocked) and Blocked Over Time',
        xaxis_title='Date',
        yaxis_title='Cumulative Count',
        legend_title='Status',
        hovermode='x unified'
    )
    # Display the plot in Streamlit
    st.plotly_chart(fig2)


    st.dataframe(genai_blocked_or_not_df, hide_index=True,column_order=["website_url","scraping_datetime","zscaler_blocked_datetime","zscaler_whitelisted_datetime"])   