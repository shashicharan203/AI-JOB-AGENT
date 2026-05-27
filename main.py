#!/usr/bin/env python
"""
Entry point for the Job Agent CLI.

Usage:
    python main.py "software engineer"
    python main.py "data scientist" --pages 2
    python main.py --help
"""

import sys
from src.cli import main

if __name__ == "__main__":
    sys.exit(main())