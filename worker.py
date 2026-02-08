# Background worker for email notifications and other async tasks
import time
import os
from app import app
from models import db

if __name__ == '__main__':
    with app.app_context():
        print("Worker started...")
        while True:
            # Check for pending tasks
            # Send email notifications
            # Process background jobs
            time.sleep(60)  # Run every 60 seconds