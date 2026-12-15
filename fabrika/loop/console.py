"""Console encoding fix — against the Windows cp1254 trap.

When stdout is a PIPE, Python uses the legacy encoding (cp1254 on Windows);
Turkish-character output dies with UnicodeEncodeError and kills the process.
The night runs hit exactly this: the summary/ledger were written, then the
`print` crashed, the exit code broke, and the log was cut short.

Solution: every CLI entry point calls `prepare()` — stdout/stderr are
reconfigured to UTF-8, and unencodable characters fall through 'replace'.
Output is not lost; the process keeps living.
"""

from __future__ import annotations

import contextlib
import sys


def prepare() -> None:
    """Reconfigures stdout/stderr as UTF-8 + replace."""
    for stream in (sys.stdout, sys.stderr):
        # Test environment uses string IO (no reconfigure); leave it alone.
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            with contextlib.suppress(ValueError):
                reconfigure(encoding="utf-8", errors="replace")
