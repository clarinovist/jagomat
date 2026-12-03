"""Catat hasil resmi Lomba oleh Guru (7f): POST `/guru/lomba/hasil` dan bagian "Hasil resmi" di `/guru/lomba`.

Memakai fixture dan helper 7d (`test_guru_lomba_v2`): dua guru, anak sendiri (a1..a4) dan anak guru lain (`lain`),
data sintetis di `ServerUji`. Urutan gerbang: gerbang, isian (400), event (404), token (403), `guru_akses` (404
identik), penugasan ke event (400). Penolakan tanpa tulis dibuktikan dengan jumlah baris `lomba_hasil_resmi`.
"""
from __future__ import annotations

import datetime
import re

import pytest

from test_guru_lomba_v2 import (  # noqa: F401 - `s` adalah fixture 7d, dipakai ulang
    ADMIN, EVENT_ID, _aktifkan, _token_halaman, _tidak_ada, raw, s,
)
import guru_lomba_http as lomba_http

RUTE_HASIL = "/guru/lomba/hasil"
PRG_DICATAT = f"/guru/lomba?hasil=dicatat&event={EVENT_ID}"
# Corexis bertanggal 12 Des 2026: Catat hasil baru dibuka pada hari lomba. Jam uji 13 Des 2026, 10.00 WIB.
EPOCH_HARI_LOMBA = int(datetime.datetime(2026, 12, 13, 3, 0, tzinfo=datetime.timezone.utc).timestamp())


@pytest.fixture(autouse=True)
def _hari_lomba_sudah_tiba(s, monkeypatch):
    monkeypatch.setattr(lomba_http, "_sekarang", lambda: EPOCH_HARI_LOMBA)


def _token_hasil(s_uji) -> str:
    """Token form Catat hasil: diambil dari form `/guru/lomba/hasil` (token Tugaskan tampil lebih dulu)."""
    kode, _, isi = raw(s_uji, "/guru/lomba")
    assert kode == 200
    awal = isi.index(b'action="' + RUTE_HASIL.encode() + b'"')
    cocok = re.search(rb'name="token" value="([^"]+)"', isi[awal:])
    assert cocok is not None, "token form Catat hasil tidak ditemukan"
    return cocok.group(1).decode()


def _catat(s_uji, siswa_id, *, token=None, hasil="perak", catatan=None, auth=None):
    data = [("token", token or _token_hasil(s_uji)), ("siswa", str(siswa_id)), ("hasil", hasil)]
    if catatan is not None:
        data.append(("catatan", catatan))
    if auth is None:
        return raw(s_uji, RUTE_HASIL, data=data)
    return raw(s_uji, RUTE_HASIL, data=data, auth=auth)


def _hasil_tersimpan(s_uji) -> list:
    with s_uji.buka() as kon:
        return [tuple(b) for b in kon.execute(
            "SELECT event_id, siswa_id, hasil, catatan, dicatat_oleh FROM lomba_hasil_resmi ORDER BY id").fetchall()]


# --- POST: catat dan upsert ------------------------------------------------------------------------

def test_catat_hasil_anak_sendiri_tersimpan_dan_prg_ke_halaman_lomba(s):
    _aktifkan(s, s.a1)

    kode, header, _ = _catat(s, s.a1, catatan="Juara harapan")

    assert kode == 303 and header["location"] == PRG_DICATAT
    assert _hasil_tersimpan(s) == [(EVENT_ID, s.a1, "perak", "Juara harapan", "guru")]


def test_catat_ulang_mengganti_hasil_dan_tidak_menggandakan_baris(s):
    _aktifkan(s, s.a1)
    _catat(s, s.a1, hasil="perak", catatan="Awal")

    kode, _, _ = _catat(s, s.a1, hasil="emas", catatan="Revisi")

    assert kode == 303
    assert _hasil_tersimpan(s) == [(EVENT_ID, s.a1, "emas", "Revisi", "guru")]


def test_catatan_kosong_atau_hanya_spasi_disimpan_sebagai_kosong(s):
    _aktifkan(s, s.a1)

    _catat(s, s.a1, catatan="   ")

    assert _hasil_tersimpan(s) == [(EVENT_ID, s.a1, "perak", None, "guru")]


def test_catatan_tepat_200_karakter_diterima(s):
    _aktifkan(s, s.a1)

    kode, _, _ = _catat(s, s.a1, catatan="x" * 200)

    assert kode == 303 and len(_hasil_tersimpan(s)[0][3]) == 200


# --- POST: penolakan tanpa tulis ---------------------------------------------------------------------

def test_catatan_lebih_dari_200_karakter_400_tanpa_tulis(s):
    _aktifkan(s, s.a1)

    kode, _, _ = _catat(s, s.a1, catatan="x" * 201)

    assert kode == 400 and _hasil_tersimpan(s) == []


def test_hasil_di_luar_empat_nilai_resmi_400_tanpa_tulis(s):
    _aktifkan(s, s.a1)

    kode, _, _ = _catat(s, s.a1, hasil="juara")

    assert kode == 400 and _hasil_tersimpan(s) == []


def test_anak_tidak_ditugaskan_ke_event_400_tanpa_tulis(s):
    _aktifkan(s, s.a1)                    # a4 milik guru ini, tetapi belum ditugaskan ke Lomba

    kode, _, _ = _catat(s, s.a4)

    assert kode == 400 and _hasil_tersimpan(s) == []


def test_token_salah_403_tanpa_tulis(s):
    _aktifkan(s, s.a1)

    kode, _, _ = _catat(s, s.a1, token="token-tidak-valid")

    assert kode == 403 and _hasil_tersimpan(s) == []


def test_token_tugaskan_tidak_berlaku_untuk_catat_hasil_403(s):
    """Domain token dipisah: token form Tugaskan (domain lain) ditolak 403 di POST hasil."""
    _aktifkan(s, s.a1)
    token_tugaskan = _token_halaman(s)

    kode, _, _ = _catat(s, s.a1, token=token_tugaskan)

    assert kode == 403 and _hasil_tersimpan(s) == []


def test_anak_guru_lain_404_identik_dan_nol_baris(s):
    """Anak guru lain SUDAH ditugaskan ke event, jadi hanya `guru_akses` yang menolak (mutation: lewati guard = baris muncul)."""
    _aktifkan(s, s.a1)
    _aktifkan(s, s.lain)
    acuan = _tidak_ada(s)

    kode, _, isi = _catat(s, s.lain, catatan="Coba")

    assert (kode, isi) == acuan
    assert _hasil_tersimpan(s) == []


def test_hasil_404_identik_saat_sakelar_lomba_mati(s, monkeypatch):
    _aktifkan(s, s.a1)
    token = _token_hasil(s)
    acuan = _tidak_ada(s)
    monkeypatch.setenv("OSN_LOMBA", "0")

    kode, _, isi = _catat(s, s.a1, token=token)

    assert (kode, isi) == acuan and _hasil_tersimpan(s) == []


def test_hasil_404_identik_untuk_admin(s):
    _aktifkan(s, s.a1)
    token = _token_hasil(s)

    kode, _, isi = _catat(s, s.a1, token=token, auth=ADMIN)

    assert (kode, isi) == _tidak_ada(s, auth=ADMIN) and _hasil_tersimpan(s) == []


# --- GET: bagian Hasil resmi di halaman Lomba -------------------------------------------------------

def test_form_hasil_hanya_untuk_anak_yang_sudah_ditugaskan(s):
    _aktifkan(s, s.a1)

    kode, _, isi = raw(s, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert kode == 200 and teks.count(f'action="{RUTE_HASIL}"') == 1
    assert f'<input type="hidden" name="siswa" value="{s.a1}">' in teks
    assert f'<input type="hidden" name="siswa" value="{s.a2}">' not in teks


def test_halaman_menampilkan_hasil_yang_sudah_dicatat_terpilih_dan_catatannya(s):
    _aktifkan(s, s.a1)
    _catat(s, s.a1, hasil="perunggu", catatan="Pertahankan")

    _, _, isi = raw(s, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert '<option value="perunggu" selected>Medali perunggu</option>' in teks
    assert '<option value="emas">Medali emas</option>' in teks
    assert 'value="Pertahankan"' in teks


def test_halaman_mengescape_catatan_guru(s):
    _aktifkan(s, s.a1)
    _catat(s, s.a1, catatan="<b>uji</b>")

    _, _, isi = raw(s, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert "&lt;b&gt;uji&lt;/b&gt;" in teks and "<b>uji</b>" not in teks


def test_banner_hasil_dicatat_tampil_dari_query(s):
    _aktifkan(s, s.a1)

    _, _, isi = raw(s, "/guru/lomba?hasil=dicatat")

    assert "Hasil lomba sudah dicatat." in isi.decode("utf-8")
