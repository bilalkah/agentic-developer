#!/bin/sh

exec python3 -I -S -B -c '
import os
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("Agentic Developer requires Python 3.11 or newer.")

root = Path(sys.argv.pop(1)).resolve().parent
sys.path.insert(0, str(root))
os.environ["AGENTIC_SOURCE_ROOT"] = str(root)

from agentic.cli import main

raise SystemExit(main())
' "$0" "$@"
