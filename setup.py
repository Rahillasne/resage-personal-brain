#!/usr/bin/env python3
"""
ReSage - AI Research Copilot
Startup script for development
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def check_env_file():
    """Check if .env file exists and create from example if needed"""
    env_file = Path("backend/.env")
    env_example = Path("backend/env.example")
    
    if not env_file.exists():
        if env_example.exists():
            print("📝 Creating .env file from template...")
            with open(env_example, 'r') as f:
                content = f.read()
            with open(env_file, 'w') as f:
                f.write(content)
            print("✅ .env file created. Please update with your API keys!")
        else:
            print("❌ No env.example file found")
            return False
    else:
        print("✅ .env file exists")
    return True

def install_dependencies():
    """Install required dependencies"""
    print("📦 Installing dependencies...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "backend/requirements.txt"], check=True)
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies")
        return False

def create_directories():
    """Create necessary directories"""
    directories = ["backend/chroma_db", "backend/uploads", "frontend/static"]
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    print("✅ Directories created")

def main():
    """Main startup function"""
    print("🚀 Starting ReSage setup...")
    
    # Check Python version
    check_python_version()
    
    # Create directories
    create_directories()
    
    # Check environment file
    if not check_env_file():
        return
    
    # Install dependencies
    if not install_dependencies():
        return
    
    print("\n🎉 Setup complete!")
    print("\n📋 Next steps:")
    print("1. Update backend/.env file with your OpenAI API key and MongoDB connection string")
    print("2. Run: python run.py")
    print("3. Open http://localhost:8000 in your browser")
    print("\n💡 For demo purposes, you can use sample documents from the 'frontend/demo' folder")

if __name__ == "__main__":
    main()
