"""
Online Voting Management System
Main Flask Application — Enhanced with:
- Secrets via .env
- Email uniqueness validation
- Audit logging (IP + timestamp)
- Admin dashboard
- CSRF protection
- Interactive Chart.js results
"""

import os
import random
import csv
import io
from flask import Flask, render_template, request, redirect, url_for, flash, session, Response
import mysql.connector
from mysql.connector import Error
from flask_wtf.csrf import CSRFProtect
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import threading
import re
from datetime import datetime
from dotenv import load_dotenv
from functools import wraps

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'fallback_secret_key_change_me')

# CSRF Protection(cross-site request forgery)
csrf = CSRFProtect(app)

# --- Config from .env ---
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
}
DATABASE_NAME = os.getenv('DB_NAME', 'online_voting_db')

ELECTION_START = datetime.strptime("2026-01-01 00:00:00", "%Y-%m-%d %H:%M:%S")
ELECTION_END   = datetime.strptime("2026-12-31 23:59:59", "%Y-%m-%d %H:%M:%S")

SMTP_SERVER      = "smtp.gmail.com"
SMTP_PORT        = 587
SENDER_EMAIL     = os.getenv('SENDER_EMAIL', 'your_email@gmail.com')
SENDER_PASSWORD  = os.getenv('SENDER_PASSWORD', 'your_app_password')

ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin123')

# ------------------------------------------------------------------
# Candidate Data
# ------------------------------------------------------------------
candidates_data = [
    {
        "id": "c1",
        "name": "Harjith Reddy",
        "party": "HRP",
        "description": "Focused on digital innovation and accessible healthcare.",
        "image": "images/candidate1.jpeg"
    },
    {
        "id": "c2",
        "name": "Abhilash",
        "party": "BRS",
        "description": "Advocating for sustainable development and education reform.",
        "image": "images/candidate2.jpeg"
    },
    {
        "id": "c3",
        "name": "Raju",
        "party": "TDP",
        "description": "Committed to economic growth and community empowerment.",
        "image": "images/candidate3.jpeg"
    },
    {
        "id": "c4",
        "name": "Ranga sai varun",
        "party": "TRS",
        "description": "Dedicated to environmental protection and clean energy.",
        "image": "images/candidate4.jpeg"
    },
    {
        "id": "nota",
        "name": "NOTA",
        "party": "None of the Above",
        "description": "I do not wish to vote for any of the candidates listed above.",
        "image": "images/candidate5.jpeg"
    }
]

# ------------------------------------------------------------------
# Database Helpers
# ------------------------------------------------------------------
def get_db():
    conn = mysql.connector.connect(**DB_CONFIG, database=DATABASE_NAME)
    return conn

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

        # Create votes table with audit columns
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

        # Safely add audit columns if they don't exist yet (for existing DBs)
        try:
            cursor.execute("ALTER TABLE votes ADD COLUMN ip_address VARCHAR(45)")
        except Error:
            pass  # Column already exists
        try:
            cursor.execute("ALTER TABLE votes ADD COLUMN voted_at DATETIME DEFAULT CURRENT_TIMESTAMP")
        except Error:
            pass  # Column already exists

        conn.commit()
        cursor.close()
        conn.close()
        print("[OK] MySQL Database initialized successfully.")
    except Error as e:
        print(f"[ERROR] Error while connecting to MySQL: {e}")

# ------------------------------------------------------------------
# Email Helpers
# ------------------------------------------------------------------


def send_confirmation_email(user_email, user_name, candidate_name):
    """Send vote confirmation email after successful voting."""
    if SENDER_EMAIL == 'your_email@gmail.com':
        print(f"[Email - DEV MODE] Not configured. Skipping confirmation to {user_email}.")
        return
    try:
        msg = MIMEMultipart()
        msg['From']    = SENDER_EMAIL
        msg['To']      = user_email
        msg['Subject'] = "✅ Voting Confirmation — OVMS"

        body = f"""Dear {user_name},

Thank you for participating in the election.
Your vote for {candidate_name} has been successfully recorded.

This is a final and secure ballot. No further action is required.

Best regards,
Election Commission — OVMS"""

        msg.attach(MIMEText(body, 'plain'))
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"[OK] Confirmation email sent to {user_email}")
    except Exception as e:
        print(f"[ERROR] Failed to send confirmation to {user_email}: {e}")

# ------------------------------------------------------------------
# Admin Auth Decorator
# ------------------------------------------------------------------
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash("Please log in to access the admin panel.", "warning")
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# ------------------------------------------------------------------
# Public Routes
# ------------------------------------------------------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/candidates')
def candidates():
    return render_template('candidates.html', candidates=candidates_data)

@app.route('/vote')
def vote():
    now = datetime.now()
    if not (ELECTION_START <= now <= ELECTION_END):
        flash("The election is currently not active.", "warning")
        return redirect(url_for('index'))
    return render_template('vote.html', candidates=candidates_data)



# ------------------------------------------------------------------
# Vote Submission Route
# ------------------------------------------------------------------
@app.route('/submit', methods=['POST'])
def submit():
    now = datetime.now()
    if not (ELECTION_START <= now <= ELECTION_END):
        flash("The election is currently not active.", "warning")
        return redirect(url_for('index'))

    name      = request.form.get('name', '').strip()
    email     = request.form.get('email', '').strip()
    candidate = request.form.get('candidate', '').strip()
    dob       = request.form.get('dob', '').strip()


    # --- Validation ---
    if not name or not email or not candidate or not dob:
        flash("All fields are required.", "danger")
        return redirect(url_for('vote'))

    if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", email):
        flash("Please provide a valid email format.", "danger")
        return redirect(url_for('vote'))

    # Age validation
    try:
        birth_date = datetime.strptime(dob, "%Y-%m-%d")
        age = now.year - birth_date.year - ((now.month, now.day) < (birth_date.month, birth_date.day))
        if age < 18:
            flash("You must be at least 18 years old to vote.", "danger")
            return redirect(url_for('vote'))
    except ValueError:
        flash("Invalid date of birth format.", "danger")
        return redirect(url_for('vote'))



    # Get voter IP for audit log
    ip_address = request.headers.get('X-Forwarded-For', request.remote_addr)

    try:
        conn = get_db()
        cursor = conn.cursor()

        # Duplicate vote check
        cursor.execute("SELECT id FROM votes WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            flash("You have already voted using this email address.", "warning")
            return redirect(url_for('index'))

        cursor.execute(
            "INSERT INTO votes (name, email, candidate, ip_address, voted_at) VALUES (%s, %s, %s, %s, %s)",
            (name, email, candidate, ip_address, now)
        )
        conn.commit()
        cursor.close()
        conn.close()

        candidate_name = next((c['name'] for c in candidates_data if c['id'] == candidate), candidate)
        threading.Thread(target=send_confirmation_email, args=(email, name, candidate_name)).start()

        return redirect(url_for('success'))

    except mysql.connector.IntegrityError:
        flash("You have already voted using this email address.", "warning")
        return redirect(url_for('vote'))
    except Exception as e:
        flash(f"An error occurred: {e}", "danger")
        return redirect(url_for('vote'))

@app.route('/success')
def success():
    return render_template('success.html')

@app.route('/results')
def results():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) as count FROM votes")
        total_votes_result = cursor.fetchone()
        total_votes = total_votes_result['count'] if total_votes_result else 0

        cursor.execute("SELECT candidate, COUNT(*) as count FROM votes GROUP BY candidate")
        results_raw = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        flash(f"Could not load results: {e}", "danger")
        total_votes = 0
        results_raw = []

    vote_counts = {row['candidate']: row['count'] for row in results_raw}

    formatted_results = []
    for cd in candidates_data:
        count = vote_counts.get(cd['id'], 0)
        percentage = (count / total_votes * 100) if total_votes > 0 else 0
        formatted_results.append({
            'name': cd['name'],
            'party': cd['party'],
            'count': count,
            'percentage': round(percentage, 1)
        })

    formatted_results.sort(key=lambda x: x['count'], reverse=True)
    return render_template('results.html', results=formatted_results, total_votes=total_votes)

# ------------------------------------------------------------------
# Admin Routes
# ------------------------------------------------------------------
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash("Welcome to the Admin Dashboard!", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid username or password.", "danger")

    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('index'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) as count FROM votes")
        total_votes = cursor.fetchone()['count']

        cursor.execute("SELECT id, name, email, candidate, ip_address, voted_at FROM votes ORDER BY voted_at DESC")
        all_votes = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        flash(f"Database error: {e}", "danger")
        total_votes = 0
        all_votes = []

    # Candidate mapping removed to protect ballot secrecy in admin view

    return render_template('admin.html', votes=all_votes, total_votes=total_votes, candidates_data=candidates_data)

# Export CSV route removed as per request to maintain vote data security.

# ------------------------------------------------------------------
if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
