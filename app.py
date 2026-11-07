#!/usr/bin/env python3
"""CLI & Web Server Entrypoint for PanelForge."""

from __future__ import annotations

import sys
from server import main

if __name__ == "__main__":
    sys.exit(main())
