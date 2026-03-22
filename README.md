# Online Voting Management System

A secure and interactive web-based voting application built with Python and Flask. This system ensures voting integrity through OTP (One-Time Password) email verification and prevents duplicate votes. It also includes a comprehensive Admin panel for monitoring results.

## 🚀 Features

*   **Secure Voter Authentication**: Requires user details and verifies identity via email using an OTP before a vote can be cast.
*   **Duplicate Vote Prevention**: Ensures that each eligible voter can only cast one vote.
*   **CSRF Protection**: Secures forms against Cross-Site Request Forgery attacks.
*   **Admin Dashboard**: A secure portal for administrators to monitor the election.
*   **Real-time Analytics**: Visualizes voting results and trends using interactive charts (powered by Chart.js).
*   **Data Export**: Allows administrators to export voting data to a CSV file for auditing and record-keeping.

## 🛠️ Technologies Used

*   **Backend**: Python, Flask
*   **Database**: SQLite (`votes.db`)
*   **Frontend**: HTML, CSS, JavaScript (Chart.js for analytics)
*   **Security**: Flask-WTF (CSRF protection), smtplib (Email OTP), .env for environment variables.

## ⚙️ Setup and Installation

### 1. Clone the repository
\`\`\`bash
git clone https://github.com/YourUsername/your-repo-name.git
cd your-repo-name
\`\`\`

### 2. Create a Virtual Environment (Recommended)
\`\`\`bash
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
\`\`\`

### 3. Install Dependencies
*(Assuming you have a requirements.txt file. If not, install Flask, Flask-WTF, python-dotenv manually)*
\`\`\`bash
pip install -r requirements.txt
\`\`\`

### 4. Configure Environment Variables
Create a `.env` file in the root directory and add your secret keys and email credentials:
\`\`\`env
# Example .env file
FLASK_SECRET_KEY=your_super_secret_key
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
\`\`\`

### 5. Run the Application
\`\`\`bash
python app.py
\`\`\`
The application will be available at `http://127.0.0.1:5000`.
