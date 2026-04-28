"""Project-root entry point.

``python agent.py`` launches the interactive CLI (same as the installed
console script ``workplace-agent``). The real logic lives in
``workplace_agent.cli.interactive``. This thin shim keeps the
``python agent.py`` convention working without forcing users to install the
package first.
"""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    # Make src/ importable when the package isn't installed yet. The
    # package import happens inside this function (after the sys.path fix)
    # on purpose: keeping it function-local avoids a module-level import
    # after executable code, which would otherwise need a lint suppression.
    src = Path(__file__).resolve().parent / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))

    from workplace_agent.cli.interactive import main as cli_main

    cli_main()


if __name__ == "__main__":
    main()
