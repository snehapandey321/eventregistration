#!/usr/bin/env python3
"""
Database setup script for Event Registration System.
This script helps create the MySQL database and tables.
"""

import mysql.connector
from mysql.connector import Error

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

def update_tables():
    """Update the existing tables in the database"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='',
            database='event_registration'
        )
        
        if connection.is_connected():
            cursor = connection.cursor()

            # Add admin_id column to events table
            try:
                cursor.execute("""
                    ALTER TABLE events 
                    ADD COLUMN admin_id INT,
                    ADD FOREIGN KEY (admin_id) REFERENCES admins(id)
                """)
                print("✅ Added admin_id column to events table!")
            except Error as e:
                if "Duplicate column name" in str(e):
                    print("ℹ️ admin_id column already exists in events table")
                else:
                    raise e

            try:
                cursor.execute("""
                    ALTER TABLE events 
                    ADD COLUMN event_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                """)
                print("✅ Added event_date column to events table!")
            except Error as e:
                if "Duplicate column name" in str(e):
                    print("ℹ️ event_date column already exists in events table")
                else:
                    raise e

            connection.commit()
            cursor.close()
            connection.close()
            return True
            
    except Error as e:
        print(f"❌ Error updating tables: {e}")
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
            
            # Create admins table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admins (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    org_name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("✅ Table 'admins' created successfully!")
            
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
            
            # Create registrations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS registrations (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    event_id INT NOT NULL,
                    full_name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) NOT NULL,
                    phone VARCHAR(20) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
                )
            """)
            print("✅ Table 'registrations' created successfully!")
            
            connection.commit()
            cursor.close()
            connection.close()
            return True
            
    except Error as e:
        print(f"❌ Error creating tables: {e}")
        return False

def main():
    """Main setup function"""
    print("=" * 50)
    print("Event Registration System - Database Setup")
    print("=" * 50)
    print()
    
    print("This script will:")
    print("1. Create the 'event_registration' database")
    print("2. Create all required tables")
    print("3. Update existing tables if needed")
    print()
    
    # input("Press Enter to continue...")
    print("Continuing automatically...")
    print()
    
    # Create database
    if create_database():
        # Create tables
        if create_tables():
            # Update tables for existing databases
            if update_tables():
                print()
                print("🎉 Database setup completed successfully!")
                print("You can now run the application with: python app.py")
            else:
                print()
                print("❌ Failed to update tables!")
        else:
            print()
            print("❌ Failed to create tables!")
    else:
        print()
        print("❌ Failed to create database!")
    
    print()
    print("=" * 50)

if __name__ == "__main__":
    main()