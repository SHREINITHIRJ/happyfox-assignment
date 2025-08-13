import streamlit as st
import mysql.connector
import pandas as pd
import json
from process_emails import matches_rule  # Import function to check email-rule matching

# ------------------- Load Rules -------------------
with open("rules.json", "r") as f:
    RULES = json.load(f)  # Load rules from JSON file

# ------------------- Database Configuration -------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "shreinithi@12",
    "database": "happyfox"
}

# ------------------- Fetch Emails from MySQL -------------------
def fetch_emails_from_db(limit=20):
    """
    Retrieve the latest 'limit' emails from the MySQL database.
    Returns a pandas DataFrame.
    """
    conn = mysql.connector.connect(**DB_CONFIG)
    df = pd.read_sql(f"SELECT * FROM emails ORDER BY date_received DESC LIMIT {limit}", conn)
    conn.close()
    return df

# Fetch emails and convert to list of dictionaries for processing
emails_df = fetch_emails_from_db()
emails = emails_df.to_dict(orient="records")

# ------------------- Streamlit Dashboard -------------------
st.title("HappyFox Email Dashboard")  # Dashboard title

# Display latest emails in a table
st.subheader("Latest Emails")
st.dataframe(emails_df)

# Display which rules are matched by each email
st.subheader("Rule Matches")
for email in emails:
    # Check all rules and get the names of matched ones
    matched_rules = [rule['name'] for rule in RULES if matches_rule(email, rule)]
    st.write(f"Email: {email['subject']} --> Matched Rules: {matched_rules}")
