"""Regresi integrasi guard lama setelah cutover ke host inline/arsip."""
from pathlib import Path
import re
import sys
from html.parser import HTMLParser

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import assistant_actions
import assistant_policy
import assistant_schema
import assistant_store
import auth
from test_assistant_actions import server as server_usulan, _buat_usulan_http, _origin
from test_assistant_context_http import server as server_konteks
from test_assistant_runtime import server, _token_guru, _consent


class Markup(HTMLParser):
    def __init__(self, isi):
        super().__init__()
        self.links = []
        self.fields = {}
        self.feed(isi)

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "a":
            self.links.append(data)
        if tag == "input" and data.get("type") == "hidden":
            self.fields[data["name"]] = data.get("value", "")


def snapshot(server):
    with server.buka() as kon:
        belajar = tuple(kon.iterdump())
    with assistant_schema.buka() as kon:
        privat = tuple(kon.iterdump())
    return belajar, privat


def post(server, token, path, data):
    return server.minta(path, cookie=token, data=data, headers=_origin(server))












def test_foreign_sumber_dan_arsip_404_identik_tanpa_mutasi(server_konteks):
    server = server_konteks
    token = _token_guru(server)
    _consent(server, token)
    _, _, asing, sesi_asing = server.konteks_ids
    sebelum = snapshot(server)
    for jenis, foreign, hilang in (
        ("anak", str(asing), "999999"),
        ("sesi", str(sesi_asing), "999999"),
        ("soal", f"{sesi_asing}:1", "999999:1"),
    ):
        a = server.minta(f"/pendamping/konteks/{jenis}/{foreign}", cookie=token)
        b = server.minta(f"/pendamping/konteks/{jenis}/{hilang}", cookie=token)
        assert a[0] == b[0] == 404 and a[1] == b[1]
    assert snapshot(server) == sebelum and not server.provider.panggilan
