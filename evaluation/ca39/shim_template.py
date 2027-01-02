#!/usr/bin/env python3
"""Constrained CA-39 openCARP simulator shim forwarding to supervisor-hosted SimBroker39."""

import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

url = os.environ.get("AUTOCARP_SIM_BROKER_URL", "")
token = os.environ.get("AUTOCARP_SIM_TOKEN", "")
if not url or not token:
    sys.stderr.write("sim broker is not configured\n")
    sys.exit(2)

sim_name = Path(sys.argv[0]).name
payload = json.dumps({"sim": sim_name, "argv": sys.argv[1:], "cwd": os.getcwd()}).encode("utf-8")
req = Request(
    url,
    data=payload,
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
    method="POST",
)
try:
    with urlopen(req, timeout=75) as resp:
        data = json.loads(resp.read().decode("utf-8"))
except HTTPError as exc:
    try:
        err = json.loads(exc.read().decode("utf-8")).get("error", str(exc))
    except Exception:
        err = str(exc)
    sys.stderr.write(f"{sim_name} rejected: {err}\n")
    sys.exit(2)
except URLError as exc:
    sys.stderr.write(f"sim broker unreachable: {exc}\n")
    sys.exit(2)

if data.get("stdout"):
    sys.stdout.write(data["stdout"])
if data.get("stderr"):
    sys.stderr.write(data["stderr"])
sys.exit(int(data.get("returncode", 1)))
