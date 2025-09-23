# ...existing code...

# Place this after app = Flask(__name__)

# ...existing code...
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import mysql.connector
import os
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import hashlib
import secrets
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

# File upload configuration
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Email configuration for password reset
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = "your-email@gmail.com"  # Configure this
SMTP_PASSWORD = "your-app-password"     # Configure this

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'event_registration'
}

def get_db_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        return None

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def generate_reset_token():
    """Generate a secure random token for password reset"""
    return secrets.token_urlsafe(32)

def send_reset_email(email, token, user_type):
    """Send password reset email"""
    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = SMTP_USERNAME
        msg['To'] = email
        msg['Subject'] = "Password Reset - Event Registration System"
        
        # Create reset link
        reset_link = f"http://localhost:5000/reset_password?token={token}&type={user_type}"
        
        # Email body
        body = f"""
        You have requested a password reset for your {user_type.replace('_', ' ')} account.
        
        Click the link below to reset your password:
        {reset_link}
        
        This link will expire in 1 hour.
        
        If you did not request this reset, please ignore this email.
        
        Best regards,
        Events Nepal Team
        """
        
        msg.attach(MIMEText(body, 'plain'))
        
        # Send email
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        text = msg.as_string()
        server.sendmail(SMTP_USERNAME, email, text)
        server.quit()
        
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

# User Registration and Login Routes
@app.route('/user/register', methods=['GET', 'POST'])
def user_register():
    if request.method == 'POST':
        full_name = request.form['full_name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        phone = request.form['phone']
        
        if not all([full_name, email, password, confirm_password, phone]):
            flash('All fields are required!', 'error')
            return redirect(url_for('user_register'))
        
        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return redirect(url_for('user_register'))
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long!', 'error')
            return redirect(url_for('user_register'))
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            try:
                hashed_password = hash_password(password)
                cursor.execute("""
                    INSERT INTO users (full_name, email, password, phone)
                    VALUES (%s, %s, %s, %s)
                """, (full_name, email, hashed_password, phone))
                connection.commit()
                flash('Registration successful! Please login.', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('unified_login'))
            except mysql.connector.IntegrityError:
                flash('Email already exists!', 'error')
                cursor.close()
                connection.close()
    
    return render_template('user_register.html')

@app.route('/login', methods=['GET', 'POST'])
def unified_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        if not email or not password:
            flash('Please fill all fields!', 'error')
            return redirect(url_for('unified_login'))
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            hashed_password = hash_password(password)
            
            # Check Super Admin
            cursor.execute("SELECT * FROM super_admins WHERE email = %s AND password = %s", 
                         (email, hashed_password))
            super_admin = cursor.fetchone()
            
            if super_admin:
                session['super_admin_id'] = super_admin['id']
                session['super_admin_username'] = super_admin['username']
                session['user_type'] = 'super_admin'
                flash('Login successful!', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('super_admin_dashboard'))
            
            # Check Admin (Organizer)
            cursor.execute("SELECT * FROM admins WHERE email = %s AND password = %s AND is_active = TRUE", 
                         (email, hashed_password))
            admin = cursor.fetchone()
            
            if admin:
                session['admin_id'] = admin['id']
                session['admin_email'] = admin['email']
                session['admin_org'] = admin['org_name']
                session['user_type'] = 'admin'
                flash('Login successful!', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('admin_dashboard'))
            
            # Check User
            cursor.execute("SELECT * FROM users WHERE email = %s AND password = %s", 
                         (email, hashed_password))
            user = cursor.fetchone()
            
            if user:
                session['user_id'] = user['id']
                session['user_name'] = user['full_name']
                session['user_email'] = user['email']
                session['user_type'] = 'user'
                flash('Login successful!', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('user_dashboard'))
            
            flash('Invalid email or password!', 'error')
            cursor.close()
            connection.close()
    
    return render_template('unified_login.html')

@app.route('/logout')
def unified_logout():
    # Clear the session first
    session.clear()
    # Store the logout message in a temporary session variable
    session['show_logout_message'] = True
    # Redirect to home page with the message
    return redirect(url_for('index'))

# User Dashboard
@app.route('/user/dashboard')
def user_dashboard():
    if 'user_id' not in session or session.get('user_type') != 'user':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        # Get user's registered events
        cursor.execute("""
            SELECT r.*, e.name as event_name, e.location, e.event_date, e.price, e.image_url
            FROM registrations r
            JOIN events e ON r.event_id = e.id
            WHERE r.user_id = %s
            ORDER BY r.created_at DESC
        """, (session['user_id'],))
        registrations = cursor.fetchall()

        # Get notifications for the user
        cursor.execute("""
            SELECT * FROM notifications
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (session['user_id'],))
        notifications = cursor.fetchall()

        cursor.close()
        connection.close()
        return render_template('user_dashboard.html', registrations=registrations, notifications=notifications)
    return render_template('user_dashboard.html', registrations=[], notifications=[])

# Super Admin Routes
@app.route('/super_admin/dashboard')
def super_admin_dashboard():
    if 'super_admin_id' not in session or session.get('user_type') != 'super_admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        # Get all admins with created_by information (if available)
        cursor.execute("""
            SELECT 
                a.*,
                COALESCE(sa.username, 'Self Registered') as created_by_username
            FROM admins a
            LEFT JOIN super_admins sa ON a.created_by = sa.id
            ORDER BY a.created_at DESC
        """)
        admins = cursor.fetchall()
        # Get statistics
        cursor.execute("SELECT COUNT(*) as total_admins FROM admins")
        total_admins = cursor.fetchone()['total_admins']
        cursor.execute("SELECT COUNT(*) as active_admins FROM admins WHERE is_active = TRUE")
        active_admins = cursor.fetchone()['active_admins']
        cursor.execute("SELECT COUNT(*) as total_events FROM events")
        total_events = cursor.fetchone()['total_events']
        cursor.execute("SELECT COUNT(*) as total_registrations FROM registrations")
        total_registrations = cursor.fetchone()['total_registrations']
        cursor.execute("SELECT COUNT(*) as total_users FROM users")
        total_users = cursor.fetchone()['total_users']
        # Get count of pending contact requests
        cursor.execute("SELECT COUNT(*) as pending_contacts FROM contact_requests WHERE status = 'pending'")
        pending_contacts = cursor.fetchone()['pending_contacts']

        # Get all events with organizer info
        cursor.execute("""
            SELECT e.*, a.org_name as organizer_name, a.email as organizer_email
            FROM events e
            LEFT JOIN admins a ON e.admin_id = a.id
            ORDER BY e.created_at DESC
        """)
        all_events = cursor.fetchall()

        cursor.close()
        connection.close()
        return render_template('super_admin_dashboard.html', 
                             admins=admins, 
                             total_admins=total_admins,
                             active_admins=active_admins,
                             total_events=total_events,
                             total_registrations=total_registrations,
                             total_users=total_users,
                             pending_contacts=pending_contacts,
                             all_events=all_events)
    return render_template('super_admin_dashboard.html', admins=[], total_admins=0, active_admins=0, total_events=0, total_registrations=0, total_users=0, all_events=[])

@app.route('/super_admin/create_admin', methods=['GET', 'POST'])
def create_admin():
    if 'super_admin_id' not in session or session.get('user_type') != 'super_admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    if request.method == 'POST':
        org_name = request.form['org_name']
        email = request.form['email']
        password = request.form['password']
        
        if not all([org_name, email, password]):
            flash('All fields are required!', 'error')
            return redirect(url_for('create_admin'))
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            try:
                hashed_password = hash_password(password)
                cursor.execute("""
                    INSERT INTO admins (org_name, email, password, created_by)
                    VALUES (%s, %s, %s, %s)
                """, (org_name, email, hashed_password, session['super_admin_id']))
                connection.commit()
                flash('Admin created successfully!', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('super_admin_dashboard'))
            except mysql.connector.IntegrityError:
                flash('Email already exists!', 'error')
                cursor.close()
                connection.close()
    
    return render_template('create_admin.html')

@app.route('/super_admin/toggle_admin/<int:admin_id>')
def toggle_admin_status(admin_id):
    if 'super_admin_id' not in session or session.get('user_type') != 'super_admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            cursor.execute("UPDATE admins SET is_active = NOT is_active WHERE id = %s", (admin_id,))
            connection.commit()
            flash('Admin status updated successfully!', 'success')
        except mysql.connector.Error as err:
            flash('Failed to update admin status.', 'error')
        cursor.close()
        connection.close()
    
    return redirect(url_for('super_admin_dashboard'))

# Admin Routes
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_id' not in session or session.get('user_type') != 'admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT 
                e.*, 
                (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id) AS registration_count
            FROM events e
            WHERE e.admin_id = %s
            ORDER BY e.created_at DESC
        """, (session['admin_id'],))
        events = cursor.fetchall()
        cursor.close()
        connection.close()
        return render_template('admin_dashboard.html', events=events, now=datetime.now)
    
    return render_template('admin_dashboard.html', events=[], now=datetime.now)

@app.route('/admin/register', methods=['GET', 'POST'])
def admin_register():
    if request.method == 'POST':
        org_name = request.form['org_name']
        email = request.form['email']
        password = request.form['password']
        
        if not all([org_name, email, password]):
            flash('All fields are required!', 'error')
            return redirect(url_for('admin_register'))
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            try:
                hashed_password = hash_password(password)
                cursor.execute("""
                    INSERT INTO admins (org_name, email, password)
                    VALUES (%s, %s, %s)
                """, (org_name, email, hashed_password))
                connection.commit()
                flash('Admin registration successful! Please login.', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('unified_login'))
            except mysql.connector.IntegrityError:
                flash('Email already exists!', 'error')
                cursor.close()
                connection.close()
    
    return render_template('admin_register.html')

@app.route('/admin/add_event', methods=['GET', 'POST'])
def add_event():
    if 'admin_id' not in session or session.get('user_type') != 'admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    if request.method == 'POST':
        name = request.form['name']
        location = request.form['location']
        price = request.form['price']
        description = request.form['description']
        
        if not all([name, location, price]):
            flash('Name, location, and price are required!', 'error')
            return redirect(url_for('add_event'))
        
        try:
            price = float(price)
        except ValueError:
            flash('Price must be a valid number!', 'error')
            return redirect(url_for('add_event'))
        
        # Handle file upload
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                if allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    import time
                    timestamp = str(int(time.time()))
                    name_part, ext = filename.rsplit('.', 1)
                    filename = f"{name_part}_{timestamp}.{ext}"
                    
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(file_path)
                    image_url = f"uploads/{filename}"
                else:
                    flash('Invalid file type. Please upload PNG, JPG, JPEG, GIF, or WEBP files only.', 'error')
                    return redirect(url_for('add_event'))
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            event_date = request.form['event_date']
            if not event_date:
                flash('Event date is required!', 'error')
                return redirect(url_for('add_event'))

            try:
                cursor.execute("""
                    INSERT INTO events (name, image_url, location, price, description, event_date, admin_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (name, image_url, location, price, description, event_date, session['admin_id']))
                connection.commit()
                flash('Event added successfully!', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('admin_dashboard'))
            except mysql.connector.Error as err:
                flash('Failed to add event. Please try again.', 'error')
                cursor.close()
                connection.close()
    
    return render_template('add_event.html')

@app.route('/admin/edit_event/<int:event_id>', methods=['GET', 'POST'])
def edit_event(event_id):
    if 'admin_id' not in session or session.get('user_type') != 'admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM events WHERE id = %s AND admin_id = %s", (event_id, session['admin_id']))
        event = cursor.fetchone()
        
        if not event:
            cursor.close()
            connection.close()
            flash('Event not found or you do not have permission to edit it!', 'error')
            return redirect(url_for('admin_dashboard'))
        
        if request.method == 'POST':
            name = request.form['name']
            location = request.form['location']
            price = request.form['price']
            description = request.form['description']
            event_date = request.form['event_date']
            
            if not all([name, location, price]):
                flash('Name, location, and price are required!', 'error')
                return redirect(url_for('edit_event', event_id=event_id))
            
            try:
                price = float(price)
            except ValueError:
                flash('Price must be a valid number!', 'error')
                return redirect(url_for('edit_event', event_id=event_id))
            if not event_date:
                flash('Event date is required!', 'error')
                return redirect(url_for('edit_event', event_id=event_id))
            
            # Handle file upload
            image_url = event.get('image_url')
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename != '':
                    if allowed_file(file.filename):
                        filename = secure_filename(file.filename)
                        import time
                        timestamp = str(int(time.time()))
                        name_part, ext = filename.rsplit('.', 1)
                        filename = f"{name_part}_{timestamp}.{ext}"
                        
                        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                        file.save(file_path)
                        image_url = f"uploads/{filename}"
                        
                        # Delete old image if it exists and is a local upload
                        if event.get('image_url') and event['image_url'].startswith('uploads/'):
                            old_file_path = os.path.join('static', event['image_url'])
                            if os.path.exists(old_file_path):
                                os.remove(old_file_path)
                    else:
                        flash('Invalid file type. Please upload PNG, JPG, JPEG, GIF, or WEBP files only.', 'error')
                        return redirect(url_for('edit_event', event_id=event_id))
            
            try:
                cursor.execute("""
                    UPDATE events 
                    SET name = %s, image_url = %s, location = %s, price = %s, description = %s, event_date = %s
                    WHERE id = %s AND admin_id = %s
                """, (name, image_url, location, price, description, event_date, event_id, session['admin_id']))
                connection.commit()

                # Notify all users registered for this event
                cursor.execute("SELECT user_id FROM registrations WHERE event_id = %s", (event_id,))
                registered_users = cursor.fetchall()
                notification_message = f"The event you registered for ('{name}') has been updated. Please check the event details for changes."
                for user in registered_users:
                    # user could be a tuple (user_id,) if not using dictionary=True
                    user_id = user['user_id'] if isinstance(user, dict) and 'user_id' in user else user[0]
                    cursor.execute("""
                        INSERT INTO notifications (user_id, event_id, message)
                        VALUES (%s, %s, %s)
                    """, (user_id, event_id, notification_message))
                connection.commit()

                flash('Event updated successfully!', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('admin_dashboard'))
            except mysql.connector.Error as err:
                flash('Failed to update event. Please try again.', 'error')
                cursor.close()
                connection.close()
        
        cursor.close()
        connection.close()
        return render_template('edit_event.html', event=event)
    
    flash('Event not found!', 'error')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_event/<int:event_id>')
def delete_event(event_id):
    if 'admin_id' not in session or session.get('user_type') != 'admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute("SELECT image_url FROM events WHERE id = %s AND admin_id = %s", 
                         (event_id, session['admin_id']))
            event = cursor.fetchone()
            
            if not event:
                flash('Event not found or you do not have permission to delete it!', 'error')
                cursor.close()
                connection.close()
                return redirect(url_for('admin_dashboard'))
            
            cursor.execute("DELETE FROM events WHERE id = %s AND admin_id = %s", 
                         (event_id, session['admin_id']))
            connection.commit()
            
            if event and event['image_url'] and event['image_url'].startswith('uploads/'):
                image_path = os.path.join('static', event['image_url'])
                if os.path.exists(image_path):
                    os.remove(image_path)
            
            flash('Event deleted successfully!', 'success')
        except mysql.connector.Error as err:
            flash('Failed to delete event. Please try again.', 'error')
        cursor.close()
        connection.close()
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/event/<int:event_id>/registrations')
def view_event_registrations(event_id):
    if 'admin_id' not in session or session.get('user_type') != 'admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))

    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM events WHERE id = %s AND admin_id = %s", 
                      (event_id, session['admin_id']))
        event = cursor.fetchone()
        if not event:
            cursor.close()
            connection.close()
            flash('Event not found or you do not have permission to view its registrations!', 'error')
            return redirect(url_for('admin_dashboard'))

        cursor.execute(
            """
            SELECT id, full_name, email, phone, created_at
            FROM registrations
            WHERE event_id = %s
            ORDER BY created_at DESC
            """,
            (event_id,)
        )
        registrations = cursor.fetchall()
        cursor.close()
        connection.close()

        return render_template('event_registrations.html', event=event, registrations=registrations)

# Password Reset Routes
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        user_type = request.form['user_type']
        
        if not email or not user_type:
            flash('Please fill all fields!', 'error')
            return redirect(url_for('forgot_password'))
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            
            # Check if email exists
            if user_type == 'super_admin':
                cursor.execute("SELECT * FROM super_admins WHERE email = %s", (email,))
            elif user_type == 'admin':
                cursor.execute("SELECT * FROM admins WHERE email = %s", (email,))
            elif user_type == 'user':
                cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            else:
                flash('Invalid user type!', 'error')
                return redirect(url_for('forgot_password'))
            
            user = cursor.fetchone()
            
            if user:
                # Generate reset token
                token = generate_reset_token()
                expires_at = datetime.now() + timedelta(hours=1)
                
                # Store token in database
                cursor.execute("""
                    INSERT INTO password_reset_tokens (email, token, user_type, expires_at)
                    VALUES (%s, %s, %s, %s)
                """, (email, token, user_type, expires_at))
                connection.commit()
                
                # Send email (in production, implement proper email sending)
                # For now, we'll just show the token in the flash message
                reset_link = f"http://localhost:5000/reset_password?token={token}&type={user_type}"
                flash(f'Reset link generated: {reset_link}', 'info')
                flash('In production, this would be sent to your email.', 'info')
                
            else:
                flash('Email not found!', 'error')
            
            cursor.close()
            connection.close()
    
    return render_template('forgot_password.html')

@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    token = request.args.get('token')
    user_type = request.args.get('type')
    
    if not token or not user_type:
        flash('Invalid reset link!', 'error')
        return redirect(url_for('index'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        
        # Check if token is valid
        cursor.execute("""
            SELECT * FROM password_reset_tokens 
            WHERE token = %s AND user_type = %s AND used = FALSE AND expires_at > NOW()
        """, (token, user_type))
        
        reset_token = cursor.fetchone()
        
        if not reset_token:
            flash('Invalid or expired reset link!', 'error')
            cursor.close()
            connection.close()
            return redirect(url_for('index'))
        
        if request.method == 'POST':
            new_password = request.form['password']
            confirm_password = request.form['confirm_password']
            
            if new_password != confirm_password:
                flash('Passwords do not match!', 'error')
                return redirect(url_for('reset_password', token=token, type=user_type))
            
            if len(new_password) < 6:
                flash('Password must be at least 6 characters long!', 'error')
                return redirect(url_for('reset_password', token=token, type=user_type))
            
            # Update password
            hashed_password = hash_password(new_password)
            
            if user_type == 'super_admin':
                cursor.execute("UPDATE super_admins SET password = %s WHERE email = %s", 
                             (hashed_password, reset_token['email']))
            elif user_type == 'admin':
                cursor.execute("UPDATE admins SET password = %s WHERE email = %s", 
                             (hashed_password, reset_token['email']))
            elif user_type == 'user':
                cursor.execute("UPDATE users SET password = %s WHERE email = %s", 
                             (hashed_password, reset_token['email']))
            
            # Mark token as used
            cursor.execute("UPDATE password_reset_tokens SET used = TRUE WHERE token = %s", (token,))
            
            connection.commit()
            cursor.close()
            connection.close()
            
            flash('Password reset successfully! Please login with your new password.', 'success')
            return redirect(url_for('index'))
        
        cursor.close()
        connection.close()
        return render_template('reset_password.html', token=token, user_type=user_type)
    
    flash('Error processing reset request!', 'error')
    return redirect(url_for('index'))

# Enhanced search and filter functionality
@app.route('/search_events', methods=['GET'])
def search_events():
    search_query = request.args.get('q', '').strip()
    location_filter = request.args.get('location', '').strip()
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        
        # Build search query
        query = "SELECT * FROM events WHERE 1=1"
        params = []
        
        if search_query:
            query += " AND (name LIKE %s OR description LIKE %s)"
            search_param = f"%{search_query}%"
            params.extend([search_param, search_param])
        
        if location_filter:
            query += " AND location LIKE %s"
            params.append(f"%{location_filter}%")
        
        query += " ORDER BY created_at DESC"
        
        cursor.execute(query, params)
        events = cursor.fetchall()
        cursor.close()
        connection.close()
        
        return render_template('search_results.html', events=events, search_query=search_query, location_filter=location_filter)
    
    return render_template('search_results.html', events=[], search_query=search_query, location_filter=location_filter)

@app.route('/api/events/search')
def api_search_events():
    """API endpoint for AJAX search"""
    search_query = request.args.get('q', '').strip()
    location_filter = request.args.get('location', '').strip()
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        
        query = "SELECT * FROM events WHERE 1=1"
        params = []
        
        if search_query:
            query += " AND (name LIKE %s OR description LIKE %s)"
            search_param = f"%{search_query}%"
            params.extend([search_param, search_param])
        
        if location_filter:
            query += " AND location LIKE %s"
            params.append(f"%{location_filter}%")
        
        query += " ORDER BY created_at DESC LIMIT 10"
        
        cursor.execute(query, params)
        events = cursor.fetchall()
        cursor.close()
        connection.close()
        
        return jsonify(events)
    
    return jsonify([])

# Contact Routes
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        org_name = request.form['org_name']
        contact_person = request.form['contact_person']
        email = request.form['email']
        phone = request.form['phone']
        message = request.form['message']
        
        if not all([org_name, contact_person, email, phone, message]):
            flash('All fields are required!', 'error')
            return redirect(url_for('contact'))
        
        connection = get_db_connection()
        if connection:
            cursor = connection.cursor()
            try:
                cursor.execute("""
                    INSERT INTO contact_requests 
                    (org_name, contact_person, email, phone, message)
                    VALUES (%s, %s, %s, %s, %s)
                """, (org_name, contact_person, email, phone, message))
                connection.commit()
                flash('Your message has been sent successfully! We will contact you soon.', 'success')
                cursor.close()
                connection.close()
                return redirect(url_for('contact'))
            except mysql.connector.Error as err:
                flash('Failed to send message. Please try again.', 'error')
                cursor.close()
                connection.close()
    
    return render_template('contact.html')

@app.route('/super_admin/contact_requests')
def view_contact_requests():
    if 'super_admin_id' not in session or session.get('user_type') != 'super_admin':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM contact_requests
            ORDER BY 
                CASE 
                    WHEN status = 'pending' THEN 1
                    WHEN status = 'contacted' THEN 2
                    WHEN status = 'approved' THEN 3
                    WHEN status = 'rejected' THEN 4
                END,
                created_at DESC
        """)
        contact_requests = cursor.fetchall()
        cursor.close()
        connection.close()
        return render_template('contact_requests.html', contact_requests=contact_requests)
    
    return render_template('contact_requests.html', contact_requests=[])

@app.route('/super_admin/contact_request/<int:request_id>/status', methods=['POST'])
def update_contact_request_status(request_id):
    if 'super_admin_id' not in session or session.get('user_type') != 'super_admin':
        return jsonify({'error': 'Unauthorized'}), 401
    
    status = request.json.get('status')
    if not status or status not in ['pending', 'contacted', 'approved', 'rejected']:
        return jsonify({'error': 'Invalid status'}), 400
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            cursor.execute("""
                UPDATE contact_requests 
                SET status = %s
                WHERE id = %s
            """, (status, request_id))
            connection.commit()
            cursor.close()
            connection.close()
            return jsonify({'message': 'Status updated successfully'})
        except mysql.connector.Error as err:
            cursor.close()
            connection.close()
            return jsonify({'error': 'Failed to update status'}), 500
    
    return jsonify({'error': 'Database connection failed'}), 500

@app.route('/super_admin/contact_request/<int:request_id>/note', methods=['POST'])
def add_contact_request_note(request_id):
    if 'super_admin_id' not in session or session.get('user_type') != 'super_admin':
        flash('Unauthorized!', 'error')
        return redirect(url_for('unified_login'))
    
    note = request.form.get('note')
    if not note:
        flash('Note cannot be empty!', 'error')
        return redirect(url_for('view_contact_requests'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            cursor.execute("""
                UPDATE contact_requests 
                SET notes = CONCAT(COALESCE(notes, ''), %s)
                WHERE id = %s
            """, (f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}] {note}", request_id))
            connection.commit()
            flash('Note added successfully!', 'success')
            cursor.close()
            connection.close()
        except mysql.connector.Error as err:
            flash('Failed to add note!', 'error')
            cursor.close()
            connection.close()
    
    return redirect(url_for('view_contact_requests'))

# Main Routes
@app.route('/')
def index():
    # Check if we need to show the logout message
    if session.pop('show_logout_message', False):
        flash('Logged out successfully!', 'success')
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM events ORDER BY created_at DESC")
        events = cursor.fetchall()
        cursor.close()
        connection.close()
        return render_template('index.html', events=events)
    return render_template('index.html', events=[])

@app.route('/event/<int:event_id>')
def event_detail(event_id):
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM events WHERE id = %s", (event_id,))
        event = cursor.fetchone()
        cursor.close()
        connection.close()
        
        if event:
            return render_template('event_detail.html', event=event)
    
    flash('Event not found!', 'error')
    return redirect(url_for('index'))

@app.route('/register_event/<int:event_id>', methods=['GET', 'POST'])
def register_event(event_id):
    # Check if user is logged in
    if 'user_id' not in session or session.get('user_type') != 'user':
        flash('Please login first to register for events!', 'error')
        return redirect(url_for('unified_login'))
    
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM events WHERE id = %s", (event_id,))
        event = cursor.fetchone()
        
        if not event:
            cursor.close()
            connection.close()
            flash('Event not found!', 'error')
            return redirect(url_for('index'))
        
        if request.method == 'POST':
            # Check if user already registered for this event
            cursor.execute("SELECT id FROM registrations WHERE event_id = %s AND user_id = %s", 
                         (event_id, session['user_id']))
            existing_registration = cursor.fetchone()
            
            if existing_registration:
                flash('You have already registered for this event!', 'error')
                cursor.close()
                connection.close()
                return redirect(url_for('event_detail', event_id=event_id))
            
            # Get user details
            cursor.execute("SELECT full_name, email, phone FROM users WHERE id = %s", (session['user_id'],))
            user = cursor.fetchone()
            
            try:
                cursor.execute("""
                    INSERT INTO registrations (event_id, user_id, full_name, email, phone)
                    VALUES (%s, %s, %s, %s, %s)
                """, (event_id, session['user_id'], user['full_name'], user['email'], user['phone']))
                connection.commit()
                cursor.close()
                connection.close()
                return render_template('registration_success.html')
            except mysql.connector.Error as err:
                flash('Registration failed. Please try again.', 'error')
                cursor.close()
                connection.close()
        
        cursor.close()
        connection.close()
        return render_template('register_event.html', event=event)
    
    flash('Event not found!', 'error')
    return redirect(url_for('index'))

@app.route('/cancel_registration/<int:registration_id>', methods=['POST'])
def cancel_registration(registration_id):
    if 'user_id' not in session or session.get('user_type') != 'user':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            # Only allow user to delete their own registration
            cursor.execute("DELETE FROM registrations WHERE id = %s AND user_id = %s", (registration_id, session['user_id']))
            connection.commit()
            flash('Registration cancelled successfully.', 'success')
        except Exception as e:
            flash('Failed to cancel registration.', 'error')
        cursor.close()
        connection.close()
    return redirect(url_for('user_dashboard'))

@app.route('/delete_notification/<int:notification_id>', methods=['POST'])
def delete_notification(notification_id):
    if 'user_id' not in session or session.get('user_type') != 'user':
        flash('Please login first!', 'error')
        return redirect(url_for('unified_login'))
    connection = get_db_connection()
    if connection:
        cursor = connection.cursor()
        try:
            cursor.execute("DELETE FROM notifications WHERE id = %s AND user_id = %s", (notification_id, session['user_id']))
            connection.commit()
        except Exception as e:
            flash('Failed to delete notification.', 'error')
        cursor.close()
        connection.close()
    return redirect(url_for('user_dashboard'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)
