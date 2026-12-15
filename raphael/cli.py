#!/usr/bin/env python3
"""
Raphael Agent CLI launcher.

This wrapper should behave like the installed `raphael` command, including
subcommands such as `gateway`, `cron`, and `doctor`.
"""

if __name__ == "__main__":
    from raphael_cli.main import main
    main()
