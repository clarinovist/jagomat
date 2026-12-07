"""Task 2.5 — halaman lampiran per sesi (opsi 3: /sesi/{id}/lampiran)."""

from __future__ import annotations

import base64
import struct
import sys
import zlib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import attachments  # noqa: E402
import database  # noqa: E402
import tugas_lampiran  # noqa: E402
import web  # noqa: E402
import teacher_pages  # noqa: E402


@pytest.fixture()
def db(tmp_path, monkeypatch):
    p = tmp_path / "uji.db"
    database.siapkan(p)
    monkeypatch.setattr(database, "BAWAAN", p)
    return p


def test_halaman_sesi_tidak_lagi_memuat_form_upload(db):
    """Opsi 3: upload pindah ke /sesi/{id}/lampiran — /sesi hanya koreksi."""
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "AnakUp")
        sesi_id = database.buat_sesi(kon, sid, seed=7)
        html = teacher_pages.halaman_sesi_stitch(kon, sesi_id).decode()
    assert 'action="/lampiran/' not in html
    assert 'name="foto"' not in html


def test_halaman_lampiran_memuat_form_upload(db):
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "AnakUp")
        sesi_id = database.buat_sesi(kon, sid, seed=7)
        html = teacher_pages.halaman_sesi_lampiran(kon, sesi_id).decode()  # type: ignore[union-attr]
    assert 'action="/lampiran/' in html
    assert 'type="file"' in html
    assert 'name="foto"' in html


def test_halaman_lampiran_menampilkan_daftar(db):
    """Lampiran yang sudah ada tampil sebagai tautan + statusnya."""
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "AnakUp2")
        sesi_id = database.buat_sesi(kon, sid, seed=7)
        database.simpan_lampiran(kon, sesi_id, "lembar-1.jpg", hasil_json="")
        html = teacher_pages.halaman_sesi_lampiran(kon, sesi_id).decode()  # type: ignore[union-attr]
    assert 'href="/lampiran/' in html
    assert "lembar-1.jpg" in html


def _potongan_png(jenis: bytes, isi: bytes) -> bytes:
    return struct.pack(">I", len(isi)) + jenis + isi + struct.pack(">I", zlib.crc32(jenis + isi) & 0xFFFFFFFF)


def _data_url_coretan() -> str:
    """PNG 1x1 sintetis sebagai data URL, bentuk yang dikirim kanvas papan coret."""
    png = (b"\x89PNG\r\n\x1a\n" + _potongan_png(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
           + _potongan_png(b"IDAT", zlib.compress(b"\x00\x00")) + _potongan_png(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(png).decode()


def _sesi_anak_uji(kon) -> int:
    sid = database.tambah_siswa(kon, "AnakCoret")
    return database.buat_sesi(kon, sid, seed=7)


def test_halaman_konfirmasi_coretan_tanpa_tombol_baca_ulang(db):
    """Coretan tugas tidak pernah dibaca AI (baca_ulang menolaknya), jadi tombolnya tidak ditawarkan."""
    with database.buka(db) as kon:
        sesi_id = _sesi_anak_uji(kon)
        lampiran_id = tugas_lampiran.simpan_coretan(kon, sesi_id, 1, _data_url_coretan())
        html = attachments.halaman_konfirmasi(kon, lampiran_id, ai_aktif=True).decode()
    assert f'action="/lampiran/{lampiran_id}/baca-ulang"' not in html
    assert 'class="tombol-baca-ulang"' not in html


def test_halaman_konfirmasi_foto_kertas_tetap_punya_tombol_baca_ulang(db):
    """Foto kertas (bukan tugas) tetap bisa dibaca ulang AI; penjaga coretan tidak boleh menyembunyikannya."""
    with database.buka(db) as kon:
        sesi_id = _sesi_anak_uji(kon)
        lampiran_id = database.simpan_lampiran(kon, sesi_id, "lembar-1.jpg", hasil_json="")
        html = attachments.halaman_konfirmasi(kon, lampiran_id, ai_aktif=True).decode()
    assert f'action="/lampiran/{lampiran_id}/baca-ulang"' in html


def test_pil_lampiran_tidak_menghitung_papan_coret(db):
    """Papan coret punya tempat sendiri di Tinjau; pill Lampiran hanya menghitung foto kertas dan foto tugas."""
    with database.buka(db) as kon:
        sesi_id = _sesi_anak_uji(kon)
        database.simpan_lampiran(kon, sesi_id, "lembar-1.jpg", hasil_json="")
        tugas_lampiran.simpan_coretan(kon, sesi_id, 1, _data_url_coretan())
        pil = teacher_pages._pil_sesi_stitch(kon, sesi_id, "lampiran")
    assert "Lampiran (1)" in pil
