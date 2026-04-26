import os
import re
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'agosa.db')


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    if not os.path.exists(DATABASE):
        open(DATABASE, 'w').close()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            date_of_birth TEXT NOT NULL,
            year_enrolled INTEGER NOT NULL,
            academic_status TEXT NOT NULL,
            year_left_school INTEGER,
            reason_for_leaving TEXT,
            year_completed INTEGER,
            guardian_name TEXT NOT NULL,
            school_address TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            primary_phone TEXT NOT NULL,
            whatsapp_number TEXT NOT NULL,
            current_address TEXT NOT NULL,
            country TEXT NOT NULL,
            title TEXT,
            current_status TEXT NOT NULL,
            profession TEXT,
            position_designation TEXT,
            employer TEXT,
            trade TEXT,
            business_activity TEXT,
            business_name TEXT,
            skills_available TEXT NOT NULL,
            skills_no_reason TEXT,
            skills_contributions TEXT,
            tiktok_followed TEXT,
            facebook_followed TEXT,
            financial_contribution TEXT NOT NULL,
            contribution_frequency TEXT,
            contribution_amount TEXT,
            contribution_no_reason TEXT,
            maybe_influence TEXT,
            suggestions TEXT,
            consent_given TEXT NOT NULL,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Migrate: add new columns if they don't exist
    cursor.execute("PRAGMA table_info(members)")
    columns = [row[1] for row in cursor.fetchall()]

    new_columns = {
        'tiktok_followed': 'TEXT',
        'facebook_followed': 'TEXT',
        'contribution_amount': 'TEXT',
        'maybe_influence': 'TEXT'
    }
    for col, ctype in new_columns.items():
        if col not in columns:
            cursor.execute(f'ALTER TABLE members ADD COLUMN {col} {ctype}')

    conn.commit()
    conn.close()


def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def to_int_or_none(value):
    if value is None or str(value).strip() == '':
        return None
    try:
        return int(value)
    except ValueError:
        return None


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/submit', methods=['POST'])
def submit():
    data = request.get_json() or {}
    errors = {}

    # --- Section 1: Academic & AGBL Records ---
    first_name = str(data.get('first_name', '')).strip()
    last_name = str(data.get('last_name', '')).strip()
    date_of_birth = str(data.get('date_of_birth', '')).strip()
    year_enrolled = to_int_or_none(data.get('year_enrolled'))
    academic_status = str(data.get('academic_status', '')).strip()
    year_left_school = to_int_or_none(data.get('year_left_school'))
    reason_for_leaving = str(data.get('reason_for_leaving', '')).strip() or None
    year_completed = to_int_or_none(data.get('year_completed'))
    guardian_name = str(data.get('guardian_name', '')).strip()
    school_address = str(data.get('school_address', '')).strip()

    if not first_name:
        errors['first_name'] = 'First name is required.'
    if not last_name:
        errors['last_name'] = 'Last name is required.'
    if not date_of_birth:
        errors['date_of_birth'] = 'Date of birth is required.'
    if not year_enrolled:
        errors['year_enrolled'] = 'Year enrolled is required.'
    if academic_status not in ('completed', 'left_before_completion'):
        errors['academic_status'] = 'Please select your academic status.'

    if academic_status == 'completed':
        if not year_completed:
            errors['year_completed'] = 'Year of completion is required when you have completed.'
        elif year_enrolled and year_completed < year_enrolled:
            errors['year_completed'] = 'Year completed must be greater than or equal to year enrolled.'
        year_left_school = None
        reason_for_leaving = None
    elif academic_status == 'left_before_completion':
        if not year_left_school:
            errors['year_left_school'] = 'Year left school is required.'
        year_completed = None

    if not guardian_name:
        errors['guardian_name'] = 'Guardian name is required.'
    if not school_address:
        errors['school_address'] = 'Resident address while schooling is required.'

    # --- Section 2: Contact Information ---
    email = str(data.get('email', '')).strip().lower()
    primary_phone = str(data.get('primary_phone', '')).strip()
    whatsapp_number = str(data.get('whatsapp_number', '')).strip()
    current_address = str(data.get('current_address', '')).strip()
    country = str(data.get('country', '')).strip()

    if not email:
        errors['email'] = 'Email is required.'
    elif not validate_email(email):
        errors['email'] = 'Invalid email format. Must include @ and a valid domain.'

    if not primary_phone:
        errors['primary_phone'] = 'Primary phone number is required.'
    if not whatsapp_number:
        errors['whatsapp_number'] = 'WhatsApp number is required.'
    if not current_address:
        errors['current_address'] = 'Current address is required.'
    if not country:
        errors['country'] = 'Country of residence is required.'

    # Duplicate checks
    if 'email' not in errors:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM members WHERE email = ?', (email,))
        if cursor.fetchone():
            errors['email'] = 'This email is already registered.'
        conn.close()

    if 'primary_phone' not in errors:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM members WHERE primary_phone = ?', (primary_phone,))
        if cursor.fetchone():
            errors['primary_phone'] = 'This phone number is already registered.'
        conn.close()

    # --- Section 3: Professional Identity ---
    title = str(data.get('title', '')).strip() or None
    current_status = str(data.get('current_status', '')).strip()
    profession = str(data.get('profession', '')).strip() or None
    position_designation = str(data.get('position_designation', '')).strip() or None
    employer = str(data.get('employer', '')).strip() or None
    trade = str(data.get('trade', '')).strip() or None
    business_activity = str(data.get('business_activity', '')).strip() or None
    business_name = str(data.get('business_name', '')).strip() or None

    if current_status not in ('employed', 'self_employed', 'student', 'unemployed', 'retired', 'other'):
        errors['current_status'] = 'Please select your current work status.'

    if current_status == 'employed':
        if not profession:
            errors['profession'] = 'Profession is required when employed.'
        trade = None
        business_activity = None
        business_name = None
    elif current_status == 'self_employed':
        if not trade:
            errors['trade'] = 'Trade/Profession is required when self-employed.'
        profession = None
        position_designation = None
        employer = None
    else:
        profession = None
        position_designation = None
        employer = None
        trade = None
        business_activity = None
        business_name = None

    # --- Section 4: Skills & Contribution ---
    skills_available = str(data.get('skills_available', '')).strip()
    skills_no_reason = str(data.get('skills_no_reason', '')).strip() or None
    skills_contributions = str(data.get('skills_contributions', '')).strip() or None

    if skills_available not in ('yes', 'no'):
        errors['skills_available'] = 'Please answer whether AGOSA can leverage your skills.'
    if skills_available == 'yes':
        skills_no_reason = None

    # --- Section 5: Social Media ---
    tiktok_followed = str(data.get('tiktok_followed', '')).strip() or None
    facebook_followed = str(data.get('facebook_followed', '')).strip() or None

    # --- Section 6: Financial Contribution ---
    financial_contribution = str(data.get('financial_contribution', '')).strip()
    contribution_frequency = str(data.get('contribution_frequency', '')).strip() or None
    contribution_amount = str(data.get('contribution_amount', '')).strip() or None
    contribution_no_reason = str(data.get('contribution_no_reason', '')).strip() or None
    maybe_influence = str(data.get('maybe_influence', '')).strip() or None

    if financial_contribution not in ('yes', 'no', 'maybe'):
        errors['financial_contribution'] = 'Please select your financial contribution preference.'

    if financial_contribution == 'yes':
        if not contribution_frequency:
            errors['contribution_frequency'] = 'Contribution frequency is required when Yes is selected.'
        contribution_no_reason = None
        maybe_influence = None
    elif financial_contribution == 'no':
        contribution_frequency = None
        contribution_amount = None
        maybe_influence = None
    elif financial_contribution == 'maybe':
        contribution_frequency = None
        contribution_amount = None
        contribution_no_reason = None

    # --- Section 7: Suggestions ---
    suggestions = str(data.get('suggestions', '')).strip() or None

    # --- Section 8: Consent ---
    consent_given = str(data.get('consent_given', '')).strip()
    if consent_given != 'yes':
        errors['consent_given'] = 'You must agree to the storage and use of your data before submission.'

    if errors:
        return jsonify({'success': False, 'errors': errors}), 400

    # --- Save to Database ---
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO members (
                first_name, last_name, date_of_birth, year_enrolled, academic_status,
                year_left_school, reason_for_leaving, year_completed, guardian_name, school_address,
                email, primary_phone, whatsapp_number, current_address, country,
                title, current_status, profession, position_designation, employer,
                trade, business_activity, business_name, skills_available, skills_no_reason,
                skills_contributions, tiktok_followed, facebook_followed,
                financial_contribution, contribution_frequency, contribution_amount, contribution_no_reason, maybe_influence,
                suggestions, consent_given
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            first_name, last_name, date_of_birth, year_enrolled, academic_status,
            year_left_school, reason_for_leaving, year_completed, guardian_name, school_address,
            email, primary_phone, whatsapp_number, current_address, country,
            title, current_status, profession, position_designation, employer,
            trade, business_activity, business_name, skills_available, skills_no_reason,
            skills_contributions, tiktok_followed, facebook_followed,
            financial_contribution, contribution_frequency, contribution_amount, contribution_no_reason, maybe_influence,
            suggestions, consent_given
        ))
        conn.commit()
    except sqlite3.IntegrityError as e:
        conn.close()
        if 'email' in str(e).lower():
            return jsonify({'success': False, 'errors': {'email': 'This email is already registered.'}}), 400
        return jsonify({'success': False, 'errors': {'general': 'Database error occurred.'}}), 400
    conn.close()

    return jsonify({'success': True, 'message': 'Thank you! Your AGOSA membership has been registered successfully.'})


if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
