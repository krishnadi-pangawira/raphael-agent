#!/usr/bin/env python3
"""
Raphael CLI launcher.

This wrapper should behave like the installed `raphael` command, including
subcommands such as `gateway`, `cron`, and `doctor`.
"""

if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from raphael_cli.main import main
    main()
