"""
Online Voting Management System — Streamlit version
Converted from the original Flask app. Same logic:
- Election time window
- Name / DOB / Email / Candidate validation (age 18+, email format)
- One vote per email (duplicate prevention)
- Confirmation email after voting
- Live results with percentages
- Admin login + dashboard (candidate hidden per-voter to protect ballot secrecy)
"""

import os
import re
import smtplib
import threading
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import streamlit as st
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()

# ------------------------------------------------------------------
# Config — reads from Streamlit secrets first, falls back to .env
# ------------------------------------------------------------------
def get_config(key, default=""):
    if key in st.secrets:
        return st.secrets[key]
    return os.getenv(key, default)

DB_CONFIG = {
    "host": get_config("DB_HOST", "localhost"),
    "user": get_config("DB_USER", "root"),
    "password": get_config("DB_PASSWORD", ""),
}
DATABASE_NAME = get_config("DB_NAME", "online_voting_db")

ELECTION_START = datetime.strptime("2026-01-01 00:00:00", "%Y-%m-%d %H:%M:%S")
ELECTION_END = datetime.strptime("2026-12-31 23:59:59", "%Y-%m-%d %H:%M:%S")

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = get_config("SENDER_EMAIL", "your_email@gmail.com")
SENDER_PASSWORD = get_config("SENDER_PASSWORD", "your_app_password")

ADMIN_USERNAME = get_config("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = get_config("ADMIN_PASSWORD", "admin123")

st.set_page_config(page_title="Online Voting Management System", page_icon="🗳️", layout="wide")

# ------------------------------------------------------------------
# Candidate data (same as the Flask version)
# ------------------------------------------------------------------
candidates_data = [
    {"id": "c1", "name": "Harjith Reddy", "party": "HRP",
     "description": "Focused on digital innovation and accessible healthcare."},
    {"id": "c2", "name": "Abhilash", "party": "BRS",
     "description": "Advocating for sustainable development and education reform."},
    {"id": "c3", "name": "Raju", "party": "TDP",
     "description": "Committed to economic growth and community empowerment."},
    {"id": "c4", "name": "Ranga sai varun", "party": "TRS",
     "description": "Dedicated to environmental protection and clean energy."},
    {"id": "nota", "name": "NOTA", "party": "None of the Above",
     "description": "I do not wish to vote for any of the candidates listed above."},
]

# ------------------------------------------------------------------
# Database helpers
# ------------------------------------------------------------------
def get_db():
    return mysql.connector.connect(**DB_CONFIG, database=DATABASE_NAME)

def init_db():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DATABASE_NAME}")
        conn.commit()
        cursor.close()
        conn.close()

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS votes (
                id         INT AUTO_INCREMENT PRIMARY KEY,
                name       VARCHAR(255) NOT NULL,
                email      VARCHAR(255) NOT NULL UNIQUE,
                candidate  VARCHAR(255) NOT NULL,
                ip_address VARCHAR(45),
                voted_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        cursor.close()
        conn.close()
    except Error as e:
        st.error(f"Database initialization error: {e}")

# ------------------------------------------------------------------
# Email helper
# ------------------------------------------------------------------
def send_confirmation_email(user_email, user_name, candidate_name):
    if SENDER_EMAIL == "your_email@gmail.com":
        print(f"[Email - DEV MODE] Not configured. Skipping confirmation to {user_email}.")
        return
    try:
        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = user_email
        msg["Subject"] = "✅ Voting Confirmation — OVMS"
        body = f"""Dear {user_name},

Thank you for participating in the election.
Your vote for {candidate_name} has been successfully recorded.

This is a final and secure ballot. No further action is required.

Best regards,
Election Commission — OVMS"""
        msg.attach(MIMEText(body, "plain"))
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        print(f"[ERROR] Failed to send confirmation to {user_email}: {e}")

# ------------------------------------------------------------------
# Sidebar navigation
# ------------------------------------------------------------------
st.sidebar.title("🗳️ OVMS")
page = st.sidebar.radio("Navigate", ["Home", "About", "Candidates", "Vote", "Results", "Admin"])

# ------------------------------------------------------------------
# Home
# ------------------------------------------------------------------
if page == "Home":
    st.title("The Future of Digital Democracy")
    st.markdown(
        "Exercise your right to vote from anywhere. Our secure online voting management "
        "system ensures a fair, transparent, and fast election process."
    )
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Active Candidates", "4")
    col2.metric("Secure Forms", "100%")
    col3.metric("Accessibility", "24/7")
    col4.metric("Paper Waste", "0")

# ------------------------------------------------------------------
# About
# ------------------------------------------------------------------
elif page == "About":
    st.title("About The System")
    st.markdown(
        "The Online Voting Management System (OVMS) was built to address the limitations "
        "of traditional paper-based elections. We provide a platform that guarantees complete "
        "anonymity and unparalleled security for every ballot cast."
    )
    st.subheader("🔒 Secure Online Voting")
    st.write("Utilizing robust encryption and direct database integration to prevent tampering and ensure ballot integrity.")
    st.subheader("⚖️ Fair Election Process")
    st.write('Strict "one user, one vote" validation via email constraints guarantees immediate disqualification of duplicate attempts.')
    st.subheader("📊 Digital Vote Management")
    st.write("Automated tallying provides real-time, error-free results, eliminating the human error inherent in manual counting.")

# ------------------------------------------------------------------
# Candidates
# ------------------------------------------------------------------
elif page == "Candidates":
    st.title("Meet the Candidates")
    for c in candidates_data:
        if c["id"] == "nota":
            continue
        with st.container(border=True):
            st.subheader(f"{c['name']} — {c['party']}")
            st.write(c["description"])

# ------------------------------------------------------------------
# Vote
# ------------------------------------------------------------------
elif page == "Vote":
    st.title("Cast Your Vote")
    st.caption("Secure, verified, and final. Please fill out the form carefully.")

    now = datetime.now()
    if not (ELECTION_START <= now <= ELECTION_END):
        st.warning("The election is currently not active.")
    else:
        with st.form("voting_form"):
            name = st.text_input("Full Name", placeholder="John Doe")
            dob = st.date_input("Date of Birth", min_value=datetime(1900, 1, 1))
            email = st.text_input("Email Address", placeholder="john.doe@example.com")
            candidate = st.radio(
                "Choose your candidate",
                options=[c["id"] for c in candidates_data],
                format_func=lambda cid: next(c["name"] for c in candidates_data if c["id"] == cid),
            )
            submitted = st.form_submit_button("Submit Vote", type="primary")

        if submitted:
            name = name.strip()
            email = email.strip()

            if not name or not email or not candidate or not dob:
                st.error("All fields are required.")
            elif not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", email):
                st.error("Please provide a valid email format.")
            else:
                birth_date = datetime.combine(dob, datetime.min.time())
                age = now.year - birth_date.year - ((now.month, now.day) < (birth_date.month, birth_date.day))
                if age < 18:
                    st.error("You must be at least 18 years old to vote.")
                else:
                    try:
                        conn = get_db()
                        cursor = conn.cursor()
                        cursor.execute("SELECT id FROM votes WHERE email = %s", (email,))
                        if cursor.fetchone():
                            st.warning("You have already voted using this email address.")
                        else:
                            cursor.execute(
                                "INSERT INTO votes (name, email, candidate, ip_address, voted_at) VALUES (%s, %s, %s, %s, %s)",
                                (name, email, candidate, "streamlit-client", now),
                            )
                            conn.commit()
                            candidate_name = next(c["name"] for c in candidates_data if c["id"] == candidate)
                            threading.Thread(
                                target=send_confirmation_email, args=(email, name, candidate_name)
                            ).start()
                            st.success("✅ Vote Recorded! Your vote has been securely recorded in the digital ballot box.")
                            st.balloons()
                        cursor.close()
                        conn.close()
                    except mysql.connector.IntegrityError:
                        st.warning("You have already voted using this email address.")
                    except Exception as e:
                        st.error(f"An error occurred: {e}")

# ------------------------------------------------------------------
# Results
# ------------------------------------------------------------------
elif page == "Results":
    st.title("Live Election Results")
    st.caption("Transparent and real-time tabulation of all verified digital ballots.")

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) as count FROM votes")
        total_votes = cursor.fetchone()["count"]
        cursor.execute("SELECT candidate, COUNT(*) as count FROM votes GROUP BY candidate")
        results_raw = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        st.error(f"Could not load results: {e}")
        total_votes = 0
        results_raw = []

    vote_counts = {row["candidate"]: row["count"] for row in results_raw}
    formatted_results = []
    for cd in candidates_data:
        count = vote_counts.get(cd["id"], 0)
        percentage = (count / total_votes * 100) if total_votes > 0 else 0
        formatted_results.append({
            "Candidate": cd["name"], "Party": cd["party"],
            "Votes": count, "Percentage": round(percentage, 1),
        })
    formatted_results.sort(key=lambda x: x["Votes"], reverse=True)

    st.metric("Total Votes Cast", total_votes)

    if total_votes > 0:
        chart_data = {r["Candidate"]: r["Votes"] for r in formatted_results}
        st.bar_chart(chart_data)

    st.subheader("Tabulation Standings")
    st.dataframe(formatted_results, use_container_width=True, hide_index=True)

# ------------------------------------------------------------------
# Admin
# ------------------------------------------------------------------
elif page == "Admin":
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        st.title("Admin Panel")
        st.caption("Authorized personnel only")
        with st.form("admin_login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            login_submitted = st.form_submit_button("Login to Admin", type="primary")
        if login_submitted:
            if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
                st.session_state.admin_logged_in = True
                st.rerun()
            else:
                st.error("Invalid username or password.")
    else:
        st.title("Admin Dashboard")
        st.caption("Secure election management portal")
        if st.button("Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()

        try:
            conn = get_db()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) as count FROM votes")
            total_votes = cursor.fetchone()["count"]
            # Candidate column intentionally excluded to protect ballot secrecy
            cursor.execute("SELECT id, name, email, ip_address, voted_at FROM votes ORDER BY voted_at DESC")
            all_votes = cursor.fetchall()
            cursor.close()
            conn.close()
        except Exception as e:
            st.error(f"Database error: {e}")
            total_votes = 0
            all_votes = []

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Votes Cast", total_votes)
        col2.metric("Active Candidates", len(candidates_data) - 1)
        col3.metric("Election Status", "ACTIVE")

        st.subheader("Vote Audit Log")
        if all_votes:
            st.dataframe(all_votes, use_container_width=True, hide_index=True)
        else:
            st.info("No votes recorded yet.")

# ------------------------------------------------------------------
# Init DB on first load
# ------------------------------------------------------------------
if "db_initialized" not in st.session_state:
    init_db()
    st.session_state.db_initialized = True
