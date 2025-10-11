#!/usr/bin/env python3
"""
ReSage - AI Research Copilot
Quick start script for running the application
"""

import os
import sys
import subprocess
from pathlib import Path

def check_env():
    """Check if .env file exists and has required variables"""
    env_file = Path("backend/.env")
    if not env_file.exists():
        print("❌ backend/.env file not found. Please run setup.py first or create .env manually.")
        return False
    
    with open(env_file, 'r') as f:
        content = f.read()
        
    required_vars = ["OPENAI_API_KEY", "MONGODB_URI"]
    missing_vars = []
    
    for var in required_vars:
        if f"{var}=" not in content or f"{var}=your_" in content:
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing or incomplete environment variables: {', '.join(missing_vars)}")
        print("Please update your backend/.env file with valid values.")
        return False
    
    print("✅ Environment configuration looks good")
    return True

def main():
    """Main function to run ReSage"""
    print("🚀 Starting ReSage - AI Research Copilot...")
    
    # Check environment
    if not check_env():
        print("\n💡 Quick setup:")
        print("1. Run: python setup.py")
        print("2. Edit backend/.env file with your API keys")
        print("3. Run: python run.py")
        return
    
    # Check if dependencies are installed
    try:
        import fastapi
        import langchain
        import chromadb
        print("✅ Dependencies are installed")
    except ImportError as e:
        print(f"❌ Missing dependencies: {e}")
        print("Please run: pip install -r requirements.txt")
        return
    
    # Start the application
    print("🌐 Starting ReSage server...")
    print("📱 Open your browser to: http://localhost:8000")
    print("🛑 Press Ctrl+C to stop the server")
    print("-" * 50)
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "backend.app.main:app", 
            "--host", "0.0.0.0", 
            "--port", "8000", 
            "--reload"
        ])
    except KeyboardInterrupt:
        print("\n👋 ReSage stopped. Thanks for using ReSage!")

if __name__ == "__main__":
    main()
