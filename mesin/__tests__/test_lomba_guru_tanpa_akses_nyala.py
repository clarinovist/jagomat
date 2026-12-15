"""Lomba berbayar F1 (keputusan Pemilik 15 Des 2026): guru tidak bisa menyalakan atau mematikan Mode Lomba.

Tiga jalur tulis guru ditutup: POST `/guru/lomba/tugaskan` (dihapus), aksi `mode_lomba` di `/akun` (dihapus), dan isian `aktif` di
`/anak/<id>/lomba/pengaturan`. Guru tetap boleh mengatur target dan durasi anak yang SUDAH aktif. Admin tetap bisa semuanya.
Data sintetis dari fixture `s` test_guru_lomba_v2.
"""
from __future__ import annotations

import pytest

from test_guru_lomba_v2 import (  # noqa: F401 - `s` adalah fixture 7d, dipakai ulang
    ADMIN, EVENT_ID, GURU, _aktifkan, _ambil, raw, s,
)
import account_pages  # noqa: E402
import contest_event as CE  # noqa: E402
import contest_guru_pages as H  # noqa: E402


def _tabel(s) -> list:
    with s.buka() as kon:
        return [tuple(b) for b in kon.execute("SELECT * FROM lomba_penugasan ORDER BY siswa_id, paket_id")]


def _atur(s, siswa_id, data, auth=GURU):
    return raw(s, f"/anak/{siswa_id}/lomba/pengaturan", data=data, auth=auth)


def _matikan(s, siswa_id: int) -> None:
    _aktifkan(s, siswa_id)
    with s.buka() as kon:
        kon.execute("UPDATE lomba_penugasan SET aktif = 0 WHERE siswa_id = ?", (siswa_id,))


# --- 1. Tugaskan dihapus ---------------------------------------------------------------------------

def test_post_tugaskan_sama_dengan_rute_tak_dikenal_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    sebelum = _tabel(s)
    isian = [("token", "apa-saja"), ("event", EVENT_ID), ("siswa", str(s.a2))]

    kode, _, isi = raw(s, "/guru/lomba/tugaskan", data=isian)
    acuan = raw(s, "/guru/lomba/tidak-dikenal", data=isian)

    assert kode == 404 and (kode, isi) == (acuan[0], acuan[2])
    assert _tabel(s) == sebelum


def test_halaman_lomba_guru_tanpa_form_tugaskan(s):
    _aktifkan(s, s.a1)

    kode, _, isi = raw(s, "/guru/lomba")

    teks = isi.decode("utf-8")
    assert kode == 200 and "Anak di lomba ini" in teks
    assert "/guru/lomba/tugaskan" not in teks and "Tugaskan" not in teks and 'name="siswa" value="%d"' % s.a2 not in teks
    assert 'name="aktif"' not in teks


# --- 2. aksi /akun mode_lomba dihapus ---------------------------------------------------------------

@pytest.mark.parametrize("auth", [GURU, ADMIN])
@pytest.mark.parametrize("awal_aktif,minta", [(False, "1"), (True, "0")])
def test_aksi_mode_lomba_di_akun_tidak_menulis_apa_pun(s, auth, awal_aktif, minta):
    (_aktifkan if awal_aktif else _matikan)(s, s.a1)
    sebelum = _tabel(s)

    raw(s, "/akun", auth=auth,
        data=[("aksi", "mode_lomba"), ("siswa_id", str(s.a1)), ("aktif", minta), ("section", "siswa")])

    assert _tabel(s) == sebelum


def test_aksi_mode_lomba_dijawab_seperti_aksi_tak_dikenal(s):
    with s.buka() as kon:
        hasil = account_pages.proses_akun(kon, {"aksi": "mode_lomba", "siswa_id": str(s.a1), "aktif": "1"}, GURU[0])
        acuan = account_pages.proses_akun(kon, {"aksi": "aksi-asing", "siswa_id": str(s.a1), "aktif": "1"}, GURU[0])

    assert hasil == acuan and hasil[1]


# --- 3. pengaturan per anak ------------------------------------------------------------------------

@pytest.mark.parametrize("ada_baris_mati", [False, True])
@pytest.mark.parametrize("dengan_event", [False, True])
def test_guru_menyalakan_lewat_pengaturan_404_tanpa_tulis(s, ada_baris_mati, dengan_event):
    if ada_baris_mati:
        _matikan(s, s.a1)
    sebelum = _tabel(s)
    data = [("aktif", "1"), ("target", "3")]
    if dengan_event:
        data += [("event", EVENT_ID), ("kembali", H.alamat_panel(EVENT_ID, s.a1))]

    kode, _, isi = _atur(s, s.a1, data)

    tidak_ada = raw(s, "/anak/987654/lomba")
    assert (kode, isi) == (404, tidak_ada[2])
    assert _tabel(s) == sebelum


@pytest.mark.parametrize("aktif", [[("aktif", "0")], [("aktif", "1")], []])
def test_guru_mengatur_target_tanpa_bisa_mematikan(s, aktif):
    _aktifkan(s, s.a1)

    kode, _, _ = _atur(s, s.a1, aktif + [("target", "3"), ("durasi_latihan", "20")])

    tersimpan = _ambil(s, s.a1)
    assert kode == 303
    assert (tersimpan.aktif, tersimpan.target_harian, tersimpan.durasi_latihan_detik) == (True, 3, 1200)


def test_admin_bisa_menyalakan_dan_mematikan_lewat_pengaturan(s):
    assert _atur(s, s.a1, [("aktif", "1"), ("target", "2")], auth=ADMIN)[0] == 303
    assert _ambil(s, s.a1).aktif is True
    assert _atur(s, s.a1, [("aktif", "0"), ("target", "2")], auth=ADMIN)[0] == 303
    assert _ambil(s, s.a1).aktif is False


def test_admin_tanpa_isian_aktif_400_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    sebelum = _tabel(s)

    assert _atur(s, s.a1, [("target", "3")], auth=ADMIN)[0] == 400
    assert _tabel(s) == sebelum


def test_halaman_lama_guru_tanpa_kontrol_aktif_dan_admin_tetap_punya(s):
    guru = raw(s, f"/anak/{s.a1}/lomba")[2].decode("utf-8")
    admin = raw(s, f"/anak/{s.a1}/lomba", auth=ADMIN)[2].decode("utf-8")

    assert "Belum aktif" in guru and H.TEKS_HANYA_ADMIN in guru
    assert 'name="aktif"' not in guru and "/lomba/pengaturan" not in guru
    assert 'name="aktif" value="1"' in admin and H.TEKS_HANYA_ADMIN not in admin


def test_kartu_pengaturan_anak_aktif_hanya_admin_yang_melihat_pilihan_aktif(s):
    """Halaman lama untuk anak yang SUDAH aktif: guru dapat form target tanpa pilihan aktif/mati."""
    _aktifkan(s, s.a1)
    siswa = {"id": s.a1, "nama": "Anak Uji"}
    with s.buka() as kon:
        paket = CE.paket_tampilan(kon, EVENT_ID)

    guru = H.kartu_pengaturan(siswa, _ambil(s, s.a1), paket, token="t")
    admin = H.kartu_pengaturan(siswa, _ambil(s, s.a1), paket, token="t", boleh_aktif=True)

    assert 'name="target"' in guru and 'name="aktif"' not in guru
    assert 'name="aktif" value="1" checked' in admin
