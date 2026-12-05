"""Allow invoking via `python -m profile_os`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
