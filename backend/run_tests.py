#!/usr/bin/env python3
"""
Test runner for AgentBuilder
"""

import sys
import subprocess
from pathlib import Path

def run_tests(test_path=None, verbose=False):
    """Run pytest with appropriate settings"""
    
    cmd = [
        sys.executable, 
        "-m", 
        "pytest",
        "-v" if verbose else "-q",
        "--tb=short",
        "--disable-warnings"
    ]
    
    if test_path:
        cmd.append(test_path)
    else:
        cmd.append("tests/")
    
    print(f"Running: {' '.join(cmd)}")
    print("-" * 60)
    
    result = subprocess.run(cmd, cwd=Path(__file__).parent)
    
    return result.returncode

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Run AgentBuilder tests")
    parser.add_argument("test_path", nargs="?", help="Specific test file or directory")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    exit_code = run_tests(args.test_path, args.verbose)
    sys.exit(exit_code)