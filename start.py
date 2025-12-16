#!/usr/bin/env python
"""
Django Backend Startup Script
Run this after setting up your environment and database
"""

import os
import sys
import subprocess

def run_command(command, description):
    print(f"\n🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        if e.stderr:
            print(e.stderr)
        return False

def main():
    print("🚀 Starting Django RAG Platform Backend Setup")
    
    # Check if virtual environment is activated
    if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("⚠️  Warning: Virtual environment not detected. Consider activating venv.")
    
    # Install dependencies
    if not run_command("pip install -r requirements.txt", "Installing dependencies"):
        return
    
    # Make migrations
    if not run_command("python manage.py makemigrations", "Creating migrations"):
        return
    
    # Apply migrations
    if not run_command("python manage.py migrate", "Applying migrations"):
        return
    
    # Setup demo data
    if not run_command("python manage.py setup_demo_data", "Setting up demo data"):
        return
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Demo Accounts Created:")
    print("   Super Admin: admin@example.com / admin123")
    print("   Admin: admin@demo.com / demo123")
    print("   Manager: manager@demo.com / demo123")
    print("   Educator: educator@demo.com / demo123")
    print("   Learner: learner@demo.com / demo123")
    
    print("\n🔧 Next Steps:")
    print("   1. Copy .env.example to .env and configure your settings")
    print("   2. Start Redis server")
    print("   3. Start Celery worker: celery -A core worker -l info")
    print("   4. Start Django server: python manage.py runserver")
    print("   5. Access admin at: http://localhost:8000/admin/")
    print("\n🔐 Security Features Implemented:")
    print("   ✅ Role-based queryset filtering")
    print("   ✅ Object-level permissions")
    print("   ✅ Comprehensive audit logging")
    print("   ✅ Production-grade invitations")
    print("   ✅ Memory-efficient reporting")
    print("   ✅ Database hardening with constraints")
    print("\n📋 See SECURITY_FIXES.md for detailed implementation notes")
    
    # Ask if user wants to start the server
    start_server = input("\n🚀 Start Django development server now? (y/N): ")
    if start_server.lower() in ['y', 'yes']:
        print("\n🌐 Starting Django development server...")
        os.system("python manage.py runserver")

if __name__ == "__main__":
    main()