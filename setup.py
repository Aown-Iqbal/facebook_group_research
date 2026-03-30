#!/usr/bin/env python3
"""
Setup script for Facebook Group Research Automation Tool
"""

import os
import sys
import subprocess
from pathlib import Path


def check_python_version():
    """Check Python version compatibility"""
    required_version = (3, 8)
    current_version = sys.version_info[:2]

    if current_version < required_version:
        print(f"Error: Python {required_version[0]}.{required_version[1]}+ required")
        print(f"Current version: {sys.version}")
        return False
    return True


def install_dependencies():
    """Install required Python packages"""
    print("Installing dependencies...")

    requirements_file = Path("requirements.txt")
    if not requirements_file.exists():
        print("Error: requirements.txt not found")
        return False

    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
        ])
        print("Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error installing dependencies: {e}")
        return False


def install_playwright():
    """Install Playwright browsers"""
    print("Installing Playwright browsers...")

    try:
        # Install Playwright Python package if not already installed
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "playwright"
        ])

        # Install Chromium browser
        subprocess.check_call([
            sys.executable, "-m", "playwright", "install", "chromium"
        ])

        print("Playwright browsers installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error installing Playwright: {e}")
        return False


def create_directories():
    """Create necessary directories"""
    print("Creating directory structure...")

    directories = [
        "data/raw",
        "data/processed",
        "data/reports",
        "logs",
        "sessions",
        "config"
    ]

    for directory in directories:
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        print(f"  Created: {directory}")

    return True


def copy_config_templates():
    """Copy configuration templates if they don't exist"""
    print("Setting up configuration...")

    config_files = {
        "config/settings.yaml": """# Facebook Group Research Configuration

facebook:
  base_url: "https://www.facebook.com"
  login_url: "https://www.facebook.com/login"
  groups_url: "https://www.facebook.com/groups"

  browser:
    headless: false
    slow_mo: 100
    viewport:
      width: 1920
      height: 1080

search:
  keywords:
    - "Shopify store owners"
    - "E-commerce dropshipping help"
    - "DTC brand founders"
    - "Amazon FBA sellers support"

  filters:
    min_members: 5000

audit:
  posts_to_check: 10
  min_comments_per_post: 5
  spam_threshold: 0.5

reporting:
  output_file: "data/reports/ecommerce_leads.md"
""",
        "config/keywords.yaml": """# Keyword configurations

search_phrases:
  ecommerce:
    - "Shopify store"
    - "ecommerce store"
    - "online business"
    - "dropshipping"

pain_points:
  marketing:
    - "conversion rate"
    - "traffic"
    - "SEO"
  technical:
    - "website down"
    - "payment gateway"
    - "shipping issues"
"""
    }

    for file_path, content in config_files.items():
        path = Path(file_path)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"  Created: {file_path}")
        else:
            print(f"  Exists: {file_path}")

    return True


def setup_environment():
    """Set up environment variables"""
    print("Setting up environment...")

    env_example = """# Facebook Group Research Environment Variables
# Copy this to .env and fill in your values

# Facebook credentials (for automated login - optional)
# FACEBOOK_EMAIL=your_email@example.com
# FACEBOOK_PASSWORD=your_password

# Proxy settings (optional)
# HTTP_PROXY=http://proxy.example.com:8080
# HTTPS_PROXY=http://proxy.example.com:8080

# Logging level
LOG_LEVEL=INFO

# Data retention (days)
DATA_RETENTION_DAYS=7
"""

    env_file = Path(".env")
    if not env_file.exists():
        env_file.write_text(env_example, encoding="utf-8")
        print("  Created: .env (edit with your settings)")
    else:
        print("  Exists: .env")

    return True


def verify_installation():
    """Verify the installation was successful"""
    print("\nVerifying installation...")

    checks = [
        ("Python version", check_python_version()),
        ("Requirements", Path("requirements.txt").exists()),
        ("Main script", Path("main.py").exists()),
        ("Source directory", Path("src").exists()),
        ("Config directory", Path("config").exists()),
    ]

    all_passed = True
    for check_name, passed in checks:
        status = "✓" if passed else "✗"
        print(f"  {status} {check_name}")
        if not passed:
            all_passed = False

    return all_passed


def print_next_steps():
    """Print next steps for the user"""
    print("\n" + "="*60)
    print("SETUP COMPLETE")
    print("="*60)
    print("\nNext steps:")
    print("1. Review configuration files in 'config/' directory")
    print("2. Edit 'config/settings.yaml' with your search criteria")
    print("3. Run the tool: python main.py")
    print("4. Log in to Facebook when the browser opens")
    print("\nFor more information, see README.md")
    print("="*60)


def main():
    """Main setup function"""
    print("Facebook Group Research Automation Tool - Setup")
    print("="*60)

    # Check Python version
    if not check_python_version():
        sys.exit(1)

    # Create directories
    if not create_directories():
        sys.exit(1)

    # Copy config templates
    if not copy_config_templates():
        sys.exit(1)

    # Setup environment
    if not setup_environment():
        sys.exit(1)

    # Install dependencies
    if not install_dependencies():
        sys.exit(1)

    # Install Playwright
    if not install_playwright():
        sys.exit(1)

    # Verify installation
    if not verify_installation():
        print("\nInstallation verification failed")
        sys.exit(1)

    # Print next steps
    print_next_steps()


if __name__ == "__main__":
    main()