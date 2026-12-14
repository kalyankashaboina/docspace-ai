import subprocess
import sys


def run(command: list[str]) -> None:
    print(f"\n>>> {' '.join(command)}")

    result = subprocess.run(command)

    if result.returncode != 0:
        sys.exit(result.returncode)


def main() -> None:
    run(["ruff", "format", "app"])
    run(["ruff", "check", "app", "--fix"])

    print("\nAll checks passed!")


if __name__ == "__main__":
    main()
