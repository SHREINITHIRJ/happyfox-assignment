import streamlit as st
import mysql.connector
import pandas as pd
import json
from process_emails import matches_rule  # import your function

# ----------------------
# Load rules from JSON
# ----------------------
with open("rules.json", "r") as f:
    RULES = json.load(f)

# ----------------------
# Connect to MySQL and fetch latest emails
# ----------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "shreinithi@12",
    "database": "happyfox"
}

def fetch_emails_from_db(limit=20):
    conn = mysql.connector.connect(**DB_CONFIG)
    df = pd.read_sql(f"SELECT * FROM emails ORDER BY date_received DESC LIMIT {limit}", conn)
    conn.close()
    return df

emails_df = fetch_emails_from_db()
emails = emails_df.to_dict(orient="records")

# ----------------------
# Streamlit UI
# ----------------------
st.title("HappyFox Email Dashboard")

st.subheader("Latest Emails")
st.dataframe(emails_df)

st.subheader("Rule Matches")
for email in emails:
    matched_rules = [rule['name'] for rule in RULES if matches_rule(email, rule)]
    st.write(f"Email: {email['subject']} --> Matched Rules: {matched_rules}")
