# -*- coding: utf-8 -*-
"""Позволяет запускать CLI через python -m starmap."""
import sys

from .tonight import main

if __name__ == "__main__":
    sys.exit(main())
