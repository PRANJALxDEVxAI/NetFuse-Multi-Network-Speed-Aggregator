"""
Time NetFuse against aria2c (single network) on the same link.

    python tools/benchmark_aria2.py <url>

aria2c must be on PATH.
"""

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from netfuse.downloader.multi_manager import download_multi


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    url = sys.argv[1]

    with tempfile.TemporaryDirectory() as folder:
        start = time.perf_counter()
        result = download_multi(url, str(Path(folder) / "netfuse.bin"))
        netfuse = time.perf_counter() - start
        print(f"NetFuse: {netfuse:.1f}s via {', '.join(result.adapters_used)}")

        if not shutil.which("aria2c"):
            print("aria2c not found, skipping.")
            return
        start = time.perf_counter()
        subprocess.run(["aria2c", "-x4", "-s4", "-d", folder, "-o", "aria2.bin", url], check=True)
        print(f"aria2c:  {time.perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()
