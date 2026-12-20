import sys
import os
from pathlib import Path

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf8")
if os.name == "nt":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from salon.__main__ import main

if __name__ == "__main__":
    main()
