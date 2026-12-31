"""One UTF-8 JSON task per isolated process, with cooperative cancellation."""

import json
import os
import sys
import threading
from pathlib import Path

if not (Path(__file__).parent / "catalog.json").exists():
    os.environ["RICE_TEST_WINDOWS_BACKEND"] = "yes"
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))


def main():
    import engine
    from common import Cancelled, cancel_event

    def monitor():
        # The parent holds stdin open until completion. C or parent exit cancels.
        try:
            command = os.read(0, 1)
        except OSError:
            command = b""
        if command in (b"C", b""):
            cancel_event.set()

    try:
        req = json.loads(sys.stdin.buffer.readline(4 * 1024 * 1024))
        if req.pop("cancellable", False):
            threading.Thread(target=monitor, daemon=True).start()
        result = engine.run(req)
    except Cancelled:
        result = {"cancelled": True}
    except Exception as e:
        result = {"error": engine.short_error(e)}
    sys.stdout.buffer.write(json.dumps(result).encode("ascii") + b"\n")
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
