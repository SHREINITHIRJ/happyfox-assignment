# HappyFox Backend Assignment – Email Automation

## Overview

This project implements an **Email Automation System** that:

- Fetches emails from Gmail using the **Gmail API**.
- Stores emails in a **MySQL database**.
- Applies **rules** from `rules.json` to filter and categorize emails.
- Performs actions such as marking read/unread and moving to labels/folders.

---

## Features

- **Gmail API Integration** – Authenticates with OAuth2 and retrieves messages.
- **MySQL Storage** – Saves fetched email details into a database for later processing.
- **Dynamic Rules** (`rules.json`) –  
  - Match based on sender, subject keywords, or received date.  
  - Supports `"match": "all"` or `"match": "any"`.
- **Actions** – Mark emails as read/unread or move them to labels/folders.
- **Logging** – Displays matched rules and applied actions in the console.

---

## Project Structure

happyfox-assignment/
│
├── fetch_emails.py       # Fetch emails from Gmail & store in MySQL
├── process_emails.py     # Apply rules to stored emails & take actions
├── rules.json            # Rules configuration
├── requirements.txt      # Python dependencies
├── run_all.py            # (Optional) Run fetch + process together
├── run_tests.py          # Run all tests with coverage
├── tests/                # Unit & integration tests
├── screenshots/
│   ├── dashboard.png
│   ├── mysql_emails.png
│   └── coveragereport.png
├── app.py                # (Optional) Streamlit dashboard to view emails and rules
└── README.md             # Documentation

## Prerequisites

- **Python** 3.8+
- **MySQL** installed & running
- A **Google Cloud Project** with the **Gmail API** enabled

---

## Setup

1. **Clone the repository**
  
    ```bash
    git clone <repo_url>
    cd happyfox-assignment
    ```

2. **Install dependencies**
  
    ```bash
    pip install -r requirements.txt
    ```

3. **Set up MySQL database**
  
    ```sql
    CREATE DATABASE happyfox;
    USE happyfox;
    CREATE TABLE emails (
        id VARCHAR(255) PRIMARY KEY,
        sender VARCHAR(255),
        subject TEXT,
        body TEXT,
        date_received DATETIME,
        processed BOOLEAN DEFAULT FALSE
    );
    ```

4. **Create Google OAuth credentials**
    - Go to [Google Cloud Console](https://console.cloud.google.com/) → **APIs & Services** → **Credentials**.
    - Create **OAuth Client ID** → Select **Desktop App**.
    - Download `credentials.json` into the project root.

---

## Usage

Fetch emails & store in MySQL:

```bash
python fetch_emails.py
```

Process stored emails using rules:

```bash
python process_emails.py

---
## Optional Dashboard (Streamlit)
To make viewing emails and rule matches easier, a simple Streamlit dashboard is included.

Run the dashboard with:
streamlit run app.py

## Author
Shrei Nithi RJ
