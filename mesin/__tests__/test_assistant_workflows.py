"""Alur UI Pendamping setelah cutover penuh ke host inline dan arsip akun."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_context
import assistant_policy
import assistant_schema
import assistant_store
import auth
import sessions
from test_assistant_actions import server as server_usulan, _buat_usulan_http, _origin
from test_assistant_runtime import server, _token_guru, _consent


def _post(server, token, path, data):
    return server.minta(path, cookie=token, data=data, headers=_origin(server))


def _snapshot_privat():
    with assistant_schema.buka() as kon:
        return tuple(kon.iterdump())














