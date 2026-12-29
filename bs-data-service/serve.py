#!/usr/bin/env python3
"""The data service: fetches everything the displays show, and shares it as files and over HTTP.

  python3 bs-data-service/serve.py                    run it, on http://localhost:8342
  python3 bs-data-service/serve.py --once             look once at everything, then stop
  python3 bs-data-service/serve.py --once moon plane  just these

Docker does this for you: see compose.yaml. What it hands out is described in bs-data-service/README.md."""
import argparse
import os
import signal
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from feeds import all_feeds
from report import Reporter
from runner import Runner
from store import Store
import web


def settings():
    """settings.env, for running without Docker. Real environment variables win."""
    try:
        with open(os.path.join(HERE, "..", "settings.env")) as f:
            for line in f:
                key, equals, value = line.strip().partition("=")
                if equals and not key.startswith("#"):
                    os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("feeds", nargs="*", help="only these: " + ", ".join(all_feeds()))
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--folder", default=os.environ.get("DATA_FOLDER", os.path.join(HERE, "shared")))
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to let other machines in")
    ap.add_argument("--port", type=int, default=8342)
    a = ap.parse_args()
    settings()
    feeds = all_feeds()
    if set(a.feeds) - set(feeds):
        ap.error("feeds are: " + ", ".join(feeds))
    runner = Runner({k: f for k, f in feeds.items() if not a.feeds or k in a.feeds}, Store(a.folder))
    if a.once:
        looks = [threading.Thread(target=runner.run, args=(name,)) for name in runner.jobs]
        for t in looks: t.start()
        for t in looks: t.join()
        for name, f in runner.status()["feeds"].items():
            print(f"{name:16}{f['state']:9}{f['took_ms'] or 0:6} ms  {f['error'] or ''}")
        return
    server = web.serve(runner, a.host, a.port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"{len(runner.jobs)} feeds, on http://{a.host}:{a.port}", flush=True)
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, runner.stop)
    runner.report = Reporter(runner, os.environ.get("MAC_DISPLAY", ""))
    runner.report.start()
    runner.start()                                          # until stopped
    runner.report.stop()
    server.server_close()


if __name__ == "__main__":
    main()
