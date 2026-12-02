"""
Run dbt with connection settings from the project's .env file.

Run from the civicpulse folder:
    python dbt/run_dbt.py build        # runs models and tests
    python dbt/run_dbt.py docs generate
Any arguments are passed to dbt. The profile is read from this dbt/ folder.
"""
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE.parent / ".env")

cmd = [sys.executable, "-c", "from dbt.cli.main import cli; cli()", *sys.argv[1:],
       "--project-dir", str(HERE), "--profiles-dir", str(HERE)]
sys.exit(subprocess.run(cmd, check=False).returncode)
