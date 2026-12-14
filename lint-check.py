
"""Run formatting, linting, syntax, and type checks."""

import subprocess
import sys


def run(command: list[str]) -> None:
    """Execute a command and stop if it fails."""
    print(f"\n>>> {' '.join(command)}", flush=True)

    try:
        result = subprocess.run(command, check=False)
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

    # Format Python code
    run([sys.executable, "-m", "ruff", "format", "app"])

    # Automatically fix supported lint issues
    run([sys.executable, "-m", "ruff", "check", "app", "--fix"])

    # Validate remaining lint issues
    run([sys.executable, "-m", "ruff", "check", "app"])

    # Check Python syntax
    run([sys.executable, "-m", "compileall", "-q", "app"])

    # Check type errors
    run([sys.executable, "-m", "mypy", "app"])

    print("\nAll static checks passed!", flush=True)


if __name__ == "__main__":
    main()
