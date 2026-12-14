import subprocess
import sys


def run(command: list[str]) -> None:
    print(f"\n>>> {' '.join(command)}", flush=True)

    try:
        result = subprocess.run(command, check=False)
    except FileNotFoundError:
        print(f"ERROR: Command not found: {command[0]}")
        sys.exit(1)

    if result.returncode != 0:
        sys.exit(result.returncode)


def main() -> None:
    # Format code
    run(["ruff", "format", "app"])

    # Fix lint errors
    run(["ruff", "check", "app", "--fix"])

    # Check remaining lint errors
    run(["ruff", "check", "app"])

    # Check Python syntax errors
    run([sys.executable, "-m", "compileall", "-q", "app"])

    # Check type errors (requires mypy)
    run(["mypy", "app"])

    print("\nAll static checks passed!")


if __name__ == "__main__":
    main()
