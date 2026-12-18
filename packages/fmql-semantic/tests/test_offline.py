from __future__ import annotations

import os
import subprocess
import sys

_IMPORT_LITELLM_AND_LIST_NETWORK_ATTEMPTS = """
import socket

attempts = []

def _refuse(*args, **kwargs):
    attempts.append(args)
    raise OSError("network blocked")

socket.socket.connect = _refuse
socket.getaddrinfo = _refuse
import litellm

print(len(attempts))
"""


def _network_attempts_on_import(env: dict[str, str]) -> int:
    result = subprocess.run(
        [sys.executable, "-c", _IMPORT_LITELLM_AND_LIST_NETWORK_ATTEMPTS],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return int(result.stdout.strip().splitlines()[-1])


def test_importing_litellm_makes_no_network_request():
    assert _network_attempts_on_import(dict(os.environ)) == 0


def test_litellm_fetches_its_price_map_without_the_setting():
    # Proves the check above can fail: without the setting the import does reach out.
    env = {k: v for k, v in os.environ.items() if k != "LITELLM_LOCAL_MODEL_COST_MAP"}
    assert _network_attempts_on_import(env) > 0
