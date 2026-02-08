#!/usr/bin/env python3
"""
Fix database schema for Hilda Baci Restaurant
"""

import os
import sys

# Make sure we're in the right directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Delete old database if it exists
db_path = 'instance/restaurant.db'
if os.path.exists(db_path):
    os.remove(db_path)
    print(f"✓ Deleted old database: {db_path}")

# Import app after removing old database
from app import app, db
from models.user import User

print("Creating fresh database...")

with app.app_context():
    # Create all tables
    db.create_all()
    print("✓ Created database tables")
    
    # Create admin user
    if not User.query.filter_by(email='admin@myfoodbyhilda.com').first():
        admin = User(
            email='admin@myfoodbyhilda.com',
            username='admin',
            first_name='Hilda',
            last_name='Baci',
            phone='+2348123456789',
            address='Victoria Island, Lagos',
            is_admin=True
        )
        admin.password = 'Admin123!'
        db.session.add(admin)
        db.session.commit()
        print("✓ Created admin user")
        print("  Login: admin@myfoodbyhilda.com / Admin123!")
    
    # Create test customer
    if not User.query.filter_by(email='customer@example.com').first():
        customer = User(
            email='customer@example.com',
            username='customer',
            first_name='John',
            last_name='Doe',
            phone='+2349076543210',
            address='Lekki Phase 1, Lagos'
        )
        customer.password = 'Customer123!'
        db.session.add(customer)
        db.session.commit()
        print("✓ Created test customer")
        print("  Login: customer@example.com / Customer123!")

print("\n✅ Database fixed successfully!")
print("\nNow run: python app.py")