#!/usr/bin/env python3
"""Are there known security problems in what the two services are built from? Everything's pinned, so fixes don't come by themselves. Run it once a month.

  python3 check-packages.py

It asks osv.dev about each package, and PyPI for the newest version. To update one: change it in both requirements.in files, then in each folder
  pip-compile --generate-hashes --strip-extras --no-emit-index-url -o requirements.txt requirements.in
For Python itself, put the newest digest in both Dockerfiles: docker buildx imagetools inspect python:3.14-slim"""
import glob
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))


def ask(url, body=None):
    with urllib.request.urlopen(urllib.request.Request(url, body and json.dumps(body).encode()), timeout=20) as r:
        return json.load(r)


def main():
    pinned, bad = set(), 0
    for path in glob.glob(os.path.join(HERE, "bs-*", "requirements.txt")):
        with open(path) as f:
            pinned |= set(re.findall(r"^([\w.-]+)==([\w.]+)", f.read(), re.M))
    if not pinned:
        sys.exit("found no packages")
    for name, version in sorted(pinned):
        known = {v["id"]: v for v in ask("https://api.osv.dev/v1/query", dict(version=version, package=dict(name=name, ecosystem="PyPI"))).get("vulns", ())}
        newest = ask(f"https://pypi.org/pypi/{name}/json")["info"]["version"]
        bad += bool(known)
        print(f"{name} {version}: {len(known) or 'no'} known problem{'' if len(known) == 1 else 's'}" + (f". Newest is {newest}" if newest != version else ""))
        for v in known.values():
            print(f"    {v['id']}: {v.get('summary') or v.get('details', '')[:100]}")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
