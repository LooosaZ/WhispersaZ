#!/usr/bin/env python3
"""
Setup script to prepare Python environment for bundling with Electron app
This script installs required Python dependencies into a distributable location
"""
import subprocess
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
PYTHON_DIR = os.path.join(PROJECT_ROOT, 'main', 'python')

def install_dependencies():
    """Install Python dependencies"""
    print("Installing Python dependencies...")
    requirements_file = os.path.join(PYTHON_DIR, 'requirements.txt')
    
    if os.path.exists(requirements_file):
        try:
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'install', '-r', requirements_file],
                cwd=PYTHON_DIR,
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print("[OK] Dependencies installed successfully")
                return True
            else:
                print("[FAIL] Failed to install dependencies")
                print(result.stderr)
                return False
        except Exception as e:
            print(f"[ERROR] Error installing dependencies: {e}")
            return False
    else:
        print(f"Warning: {requirements_file} not found")
        return False

def main():
    """Main function"""
    print("Preparing Python environment for bundling...")
    
    if not install_dependencies():
        print("\nNote: Ensure Python and required packages are installed before building the app.")
        print("Users will need Python installed when running the bundled app.")
        return 1
    
    print("\n" + "="*50)
    print("[OK] Python environment is ready for bundling!")
    print("="*50)
    print("\nWhen building the executable:")
    print("1. The app will include Python scripts in main/python/")
    print("2. Users must have Python installed to run the app")
    print("\nTo fully bundle Python with the app, you can:")
    print("- Use a tool like PyInstaller to create standalone executables")
    print("- Or distribute with a Python installer")
    return 0

if __name__ == '__main__':
    sys.exit(main())


