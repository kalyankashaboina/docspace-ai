"""Run formatting, linting, syntax, and type checks."""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
APP_DIR = PROJECT_ROOT / "app"
SOURCE_DIRS = (
    APP_DIR,
    PROJECT_ROOT / "tests",
    PROJECT_ROOT / "alembic",
)
GENERATED_MIGRATIONS_DIR = PROJECT_ROOT / "alembic" / "versions"
PYTHON_FILES = sorted(
    str(path.relative_to(PROJECT_ROOT))
    for source_dir in SOURCE_DIRS
    for path in source_dir.rglob("*.py")
    if GENERATED_MIGRATIONS_DIR not in path.parents
)
PYTHON_FILES.extend(["lint-check.py", "main.py", "worker.py"])
PYTHON_FILES.sort()


def run(command: list[str]) -> None:
    """Execute a command and stop if it fails."""
    print(f"\n>>> {' '.join(command)}", flush=True)

    try:
        result = subprocess.run(command, check=False, cwd=PROJECT_ROOT)
    except FileNotFoundError:
        print(f"ERROR: Command not found: {command[0]}", flush=True)
        sys.exit(1)

    if result.returncode != 0:
        print(
            f"\nERROR: Command failed with exit code {result.returncode}",
            flush=True,
        )
        sys.exit(result.returncode)


def main() -> None:
    """Run all project static checks."""
    print("\nStarting Python static checks...", flush=True)

    run([sys.executable, "-m", "ruff", "format", "--check", *PYTHON_FILES])
    run([sys.executable, "-m", "ruff", "check", *PYTHON_FILES])

    # Check Python syntax
    run([sys.executable, "-m", "compileall", "-q", *PYTHON_FILES])

    # Check type errors
    run([sys.executable, "-m", "mypy", "app", "--explicit-package-bases"])

    print("\nAll static checks passed!", flush=True)


if __name__ == "__main__":
    main()
