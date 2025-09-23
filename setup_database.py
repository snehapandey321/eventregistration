#!/usr/bin/env python3
"""
Final Database setup script for Event Registration System.
This script creates the MySQL database and tables with user registration system.
"""

import mysql.connector
from mysql.connector import Error
import hashlib
import secrets

def create_database():
    """Create the event_registration database"""
    try:
        # Connect to MySQL server (without specifying database)
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password=''
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Create database
            cursor.execute("CREATE DATABASE IF NOT EXISTS event_registration")
            print("✅ Database 'event_registration' created successfully!")
            
            cursor.close()
            connection.close()
            return True
            
    except Error as e:
        print(f"❌ Error creating database: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure XAMPP is running")
        print("2. Make sure MySQL service is started in XAMPP")
        print("3. Check if you can access phpMyAdmin at http://localhost/phpmyadmin")
        return False

def create_tables():
    """Create the required tables in the database"""
    try:
        # Connect to the event_registration database
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='',
            database='event_registration'
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Create super_admins table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS super_admins (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(255) UNIQUE NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("✅ Table 'super_admins' created successfully!")
            
            # Drop existing admins table if it exists
            cursor.execute("DROP TABLE IF EXISTS admins")
            
            # Create admins table with enhanced fields
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admins (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    org_name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_by INT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (created_by) REFERENCES super_admins(id)
                )
            """)
            print("✅ Table 'admins' created successfully!")
            
            # Create users table for event attendees
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    full_name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    phone VARCHAR(20),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("✅ Table 'users' created successfully!")
            
            # Create events table with admin_id
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    image_url TEXT,
                    location VARCHAR(255) NOT NULL,
                    price DECIMAL(10,2) NOT NULL,
                    description TEXT,
                    event_date DATETIME NOT NULL,
                    admin_id INT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (admin_id) REFERENCES admins(id)
                )
            """)
            print("✅ Table 'events' created successfully!")
            
            # Create registrations table (updated to link with users)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS registrations (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    event_id INT NOT NULL,
                    user_id INT NOT NULL,
                    full_name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) NOT NULL,
                    phone VARCHAR(20) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            print("✅ Table 'registrations' created successfully!")
            
            # Create password_reset_tokens table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS password_reset_tokens (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    email VARCHAR(255) NOT NULL,
                    token VARCHAR(255) NOT NULL,
                    user_type ENUM('super_admin', 'admin', 'user') NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    used BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("✅ Table 'password_reset_tokens' created successfully!")

            # Create contact_requests table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS contact_requests (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    org_name VARCHAR(255) NOT NULL,
                    contact_person VARCHAR(255) NOT NULL,
                    email VARCHAR(255) NOT NULL,
                    phone VARCHAR(20) NOT NULL,
                    message TEXT NOT NULL,
                    status ENUM('pending', 'contacted', 'approved', 'rejected') DEFAULT 'pending',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)
            print("✅ Table 'contact_requests' created successfully!")
            print("✅ Table 'password_reset_tokens' created successfully!")
            
            connection.commit()
            cursor.close()
            connection.close()
            return True
            
    except Error as e:
        print(f"❌ Error creating tables: {e}")
        return False

def create_default_super_admin():
    """Create a default super admin account"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='',
            database='event_registration'
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Check if super admin already exists
            cursor.execute("SELECT COUNT(*) FROM super_admins")
            count = cursor.fetchone()[0]
            
            if count == 0:
                # Create default super admin
                default_password = "admin123"  # In production, this should be more secure
                hashed_password = hashlib.sha256(default_password.encode()).hexdigest()
                
                cursor.execute("""
                    INSERT INTO super_admins (username, email, password)
                    VALUES (%s, %s, %s)
                """, ("superadmin", "superadmin@eventsnepal.com", hashed_password))
                
                connection.commit()
                print("✅ Default super admin created!")
                print("   Username: superadmin")
                print("   Email: superadmin@eventsnepal.com")
                print("   Password: admin123")
                print("   ⚠️  Please change the password after first login!")
            else:
                print("ℹ️ Super admin already exists, skipping creation")
            
            cursor.close()
            connection.close()
            return True
            
    except Error as e:
        print(f"❌ Error creating super admin: {e}")
        return False

def update_existing_tables():
    """Update existing tables to match new schema"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='',
            database='event_registration'
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Add user_id column to registrations table if it doesn't exist
            try:
                cursor.execute("ALTER TABLE registrations ADD COLUMN user_id INT")
                print("✅ Added user_id column to registrations table!")
            except Error as e:
                if "Duplicate column name" in str(e):
                    print("ℹ️ user_id column already exists in registrations table")
                else:
                    raise e
            
            try:
                cursor.execute("ALTER TABLE registrations ADD FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE")
                print("✅ Added foreign key for user_id in registrations table!")
            except Error as e:
                if "Duplicate foreign key constraint" in str(e):
                    print("ℹ️ Foreign key for user_id already exists in registrations table")
                else:
                    raise e
            
            # Update existing registrations to have user_id (create default users if needed)
            cursor.execute("SELECT COUNT(*) FROM registrations WHERE user_id IS NULL")
            null_count = cursor.fetchone()[0]
            
            if null_count > 0:
                print(f"ℹ️ Found {null_count} registrations without user_id, creating default users...")
                
                # Get unique email addresses from registrations without user_id
                cursor.execute("""
                    SELECT DISTINCT email, full_name, phone 
                    FROM registrations 
                    WHERE user_id IS NULL
                """)
                registrations = cursor.fetchall()
                
                for email, full_name, phone in registrations:
                    # Check if user already exists
                    cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
                    user = cursor.fetchone()
                    
                    if not user:
                        # Create user with default password
                        default_password = "password123"
                        hashed_password = hashlib.sha256(default_password.encode()).hexdigest()
                        
                        cursor.execute("""
                            INSERT INTO users (full_name, email, password, phone)
                            VALUES (%s, %s, %s, %s)
                        """, (full_name, email, hashed_password, phone))
                        
                        user_id = cursor.lastrowid
                    else:
                        user_id = user[0]
                    
                    # Update registration with user_id
                    cursor.execute("""
                        UPDATE registrations 
                        SET user_id = %s 
                        WHERE email = %s AND user_id IS NULL
                    """, (user_id, email))
                
                print(f"✅ Created users for {len(registrations)} existing registrations!")
            
            connection.commit()
            cursor.close()
            connection.close()
            return True
            
    except Error as e:
        print(f"❌ Error updating tables: {e}")
        return False

def main():
    """Main setup function"""
    print("=" * 60)
    print("Event Registration System - Final Database Setup")
    print("=" * 60)
    print()
    
    print("This script will:")
    print("1. Create the 'event_registration' database")
    print("2. Create all required tables (including users table)")
    print("3. Update existing tables with new features")
    print("4. Create a default super admin account")
    print("5. Migrate existing registrations to new user system")
    print()
    
    input("Press Enter to continue...")
    print()
    
    # Create database
    if create_database():
        # Create tables
        if create_tables():
            # Update existing tables
            if update_existing_tables():
                # Create default super admin
                if create_default_super_admin():
                    print()
                    print("🎉 Final database setup completed successfully!")
                    print("New features added:")
                    print("• User registration system")
                    print("• Unified login for all user types")
                    print("• Role-based dashboards")
                    print("• Enhanced registration system")
                    print()
                    print("You can now run the application with: py app_final.py")
                else:
                    print("❌ Failed to create super admin!")
            else:
                print("❌ Failed to update tables!")
        else:
            print("❌ Failed to create tables!")
    else:
        print("❌ Failed to create database!")
    
    print()
    print("=" * 60)

if __name__ == "__main__":
    main()
