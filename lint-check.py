"""Run Python formatting, linting, syntax, and type checks."""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

APP_DIR = PROJECT_ROOT / "app"
TESTS_DIR = PROJECT_ROOT / "tests"
ALEMBIC_DIR = PROJECT_ROOT / "alembic"
GENERATED_MIGRATIONS_DIR = ALEMBIC_DIR / "versions"

SOURCE_DIRS = (
    APP_DIR,
    TESTS_DIR,
    ALEMBIC_DIR,
)

ROOT_SOURCE_FILES = (
    Path(__file__).resolve(),
    PROJECT_ROOT / "main.py",
    PROJECT_ROOT / "worker.py",
)


def discover_python_files() -> list[Path]:
    """Discover existing Python files in maintained source directories."""

    files: set[Path] = set()

    for source_dir in SOURCE_DIRS:
        if not source_dir.is_dir():
            continue

        for path in source_dir.rglob("*.py"):
            # Exclude generated migration files from linting.
            if GENERATED_MIGRATIONS_DIR in path.parents:
                continue

            files.add(path)

    for path in ROOT_SOURCE_FILES:
        if path.is_file():
            files.add(path)

    return sorted(files)


PYTHON_FILES = discover_python_files()

RELATIVE_PYTHON_FILES = [str(path.relative_to(PROJECT_ROOT)) for path in PYTHON_FILES]

TYPE_CHECK_PATHS = [
    str(path.relative_to(PROJECT_ROOT))
    for path in (
        APP_DIR,
        TESTS_DIR,
        PROJECT_ROOT / "main.py",
        PROJECT_ROOT / "worker.py",
    )
    if path.exists()
]


def run(command: list[str]) -> None:
    """Execute a command and stop if it fails."""

    print(f"\n>>> {' '.join(command)}", flush=True)

    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            check=False,
        )
    except FileNotFoundError:
        print(
            f"ERROR: Command not found: {command[0]}",
            flush=True,
        )
        sys.exit(1)

    if result.returncode != 0:
        print(
            f"\nERROR: Command failed with exit code {result.returncode}",
            flush=True,
        )
        sys.exit(result.returncode)


def main() -> None:
    """Run all Python static quality checks."""

    print("\nStarting Python static checks...", flush=True)

    if not PYTHON_FILES:
        print("ERROR: No Python source files found.", flush=True)
        sys.exit(1)

    print(
        f"\nDiscovered {len(PYTHON_FILES)} Python files.",
        flush=True,
    )

    # 1. Formatting check
    run(
        [
            sys.executable,
            "-m",
            "ruff",
            "format",
            "--check",
            *RELATIVE_PYTHON_FILES,
        ]
    )

    # 2. Linting
    run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            *RELATIVE_PYTHON_FILES,
        ]
    )

    # 3. Python syntax / compilation
    run(
        [
            sys.executable,
            "-m",
            "compileall",
            "-q",
            *RELATIVE_PYTHON_FILES,
        ]
    )

    # 4. Static type checking
    if TYPE_CHECK_PATHS:
        run(
            [
                sys.executable,
                "-m",
                "mypy",
                "--explicit-package-bases",
                *TYPE_CHECK_PATHS,
            ]
        )

    print("\nAll Python static checks passed!", flush=True)


if __name__ == "__main__":
    main()
