"""Pindah anggota Kelompok Mini dan tempatkan dari daftar tunggu (P9-4b2, KP-42).

Pindah = satu transaksi (lepas + tempatkan): token + tinjauan, versi penempatan, kursi/ditutup/selesai, tanpa efek saat gagal.
Data sintetis; bukti mutation dijalankan di salinan terisolasi.
"""
from __future__ import annotations

import re

import pytest

import jadwal_admin_http as ah
import jadwal_admin_pages as ui
import jadwal_mini_aksi
import jadwal_store as js
from admin_pesanan_kit import minta_admin
from cek_http_kit import minta_mentah
from jadwal_tunggu_mini import EntriAdmin
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_jadwal_admin_http import (KELOMPOK, PENEMPATAN, TAK_ADA, _aktif, _baris, _buat_kelompok,  # noqa: F401
                                    _tempat_mini, _token, _versi, admin, siap)

PINDAH = "/admin/kelas/penempatan/pindah"


def _dua(siap, admin, kuota_b=5):
    a = _buat_kelompok(siap, admin, nama="Mini A")
    b = _buat_kelompok(siap, admin, nama="Mini B", kuota=kuota_b, tanggal="2026-11-25")
    return a, b


def _isi_pindah(admin, order_id, asal, tujuan, versi=None, **ubah):
    data = _token(admin, "jadwal_pindah", {"order_id": order_id, "kelompok_id": asal,
                                           "target_revisi": versi if versi is not None else _versi(order_id)})
    data["kelompok_id"] = tujuan
    data.update(ubah)
    return data


def _kelompok_anak(order_id):
    baris = _baris("SELECT kelompok_id FROM jadwal_penempatan WHERE order_id=?", (order_id,))
    return [b["kelompok_id"] for b in baris]


def _jumlah(tabel):
    return _baris("SELECT COUNT(*) AS n FROM %s" % tabel)[0]["n"]


def test_pindah_memindah_penempatan_dan_menjaga_semua_sesi(siap, admin):
    a, b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    sesi_sebelum = _baris("SELECT id,kelompok_id,mulai,dibatalkan FROM jadwal_pertemuan ORDER BY id")
    kode, _, tajuk = minta_admin(siap, PINDAH, admin, _isi_pindah(admin, satu, a, b))
    assert kode == 303 and tajuk["Location"] == "%s?id=%s&tab=anggota" % (KELOMPOK, a)
    assert _kelompok_anak(satu) == [b]
    assert _baris("SELECT id,kelompok_id,mulai,dibatalkan FROM jadwal_pertemuan ORDER BY id") == sesi_sebelum


def test_pindah_ke_kelompok_penuh_409_tanpa_efek(siap, admin):
    a, b = _dua(siap, admin, kuota_b=1)
    satu, dua = _aktif("mini", 1, 1), _aktif("mini", 2, 2)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303 and _tempat_mini(siap, admin, dua, b)[0] == 303
    kode, _, _ = minta_admin(siap, PINDAH, admin, _isi_pindah(admin, satu, a, b))
    assert kode == 409 and _kelompok_anak(satu) == [a] and _kelompok_anak(dua) == [b]


def test_pindah_ke_kelompok_yang_sama_ditolak_tanpa_efek(siap, admin):
    a, _b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    kode, isi, _ = minta_admin(siap, PINDAH, admin, _isi_pindah(admin, satu, a, a))
    assert kode == 400 and ah.COPY_ISIAN_PINDAH in isi and _kelompok_anak(satu) == [a]


def test_pindah_ke_kelompok_tak_dikenal_atau_ngawur_ditolak_tanpa_efek(siap, admin):
    a, _b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    for tujuan in ("klp_" + "0" * 32, "ngawur", ""):
        kode, _, _ = minta_admin(siap, PINDAH, admin, _isi_pindah(admin, satu, a, tujuan))
        assert kode in (400, 404)
        assert _kelompok_anak(satu) == [a]


def test_form_basi_setelah_pindah_tidak_bisa_diputar_ulang(siap, admin):
    a, b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    c = _buat_kelompok(siap, admin, nama="Mini C", tanggal="2026-11-26")
    lama = _isi_pindah(admin, satu, a, b)
    assert minta_admin(siap, PINDAH, admin, lama)[0] == 303
    ulang = {**lama, "kelompok_id": c}
    kode, _, _ = minta_admin(siap, PINDAH, admin, ulang)
    assert kode == 409 and _kelompok_anak(satu) == [b]


def test_form_basi_setelah_lepas_dan_tempatkan_ulang_di_kelompok_sama_ditolak(siap, admin, jam):  # noqa: F811
    a, b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    lama = _isi_pindah(admin, satu, a, b)
    data = _token(admin, "jadwal_lepas", {"order_id": satu, "target_revisi": _versi(satu)})
    assert minta_admin(siap, "/admin/kelas/penempatan/lepas", admin, data)[0] == 303
    jam.nilai = "2026-11-24T03:00:00"
    assert _tempat_mini(siap, admin, satu, a)[0] == 303          # kelompok sama, versi (dibuat) baru
    kode, _, _ = minta_admin(siap, PINDAH, admin, lama)
    assert kode == 409 and _kelompok_anak(satu) == [a]


def test_form_dari_kelompok_lain_tidak_bisa_memindah_anak_yang_sudah_di_kelompok_lain(siap, admin):
    a, b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, b)[0] == 303
    # tinjauan mengaku anak di A dengan versi penempatan yang benar, padahal di B
    kode, _, _ = minta_admin(siap, PINDAH, admin, _isi_pindah(admin, satu, a, b))
    assert kode in (400, 409) and _kelompok_anak(satu) == [b]
    kode, _, _ = minta_admin(siap, PINDAH, admin, _isi_pindah(admin, satu, a, a))
    assert _kelompok_anak(satu) == [b]


def test_pindah_tanpa_penempatan_404_tanpa_efek(siap, admin):
    a, b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    data = _token(admin, "jadwal_pindah", {"order_id": satu, "kelompok_id": a, "target_revisi": "2026-11-20T00:00:00"})
    data["kelompok_id"] = b
    assert minta_admin(siap, PINDAH, admin, data)[0] == 404 and _jumlah("jadwal_penempatan") == 0


def test_pindah_ke_kelompok_ditutup_409_dan_penempatan_lama_utuh(siap, admin, jam):  # noqa: F811
    a, b = _dua(siap, admin)                    # A: 24 Nov, 27 Nov...; B: 25 Nov, 28 Nov...
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, b)[0] == 303
    jam.nilai = "2026-11-27T03:00:00"           # dua pertemuan A sudah mulai (ditutup); B baru satu
    kode, _, _ = minta_admin(siap, PINDAH, admin, _isi_pindah(admin, satu, b, a))
    assert kode == 409 and _kelompok_anak(satu) == [b]


def test_pindah_gagal_saat_menyisipkan_membatalkan_pelepasan(siap, admin, monkeypatch):
    a, b = _dua(siap, admin, kuota_b=1)
    satu, dua = _aktif("mini", 1, 1), _aktif("mini", 2, 2)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303 and _tempat_mini(siap, admin, dua, b)[0] == 303
    monkeypatch.setattr(js, "_isi_kelompok", lambda kon, kid: 0)   # lolos cek awal; trigger kuota menolak INSERT
    kode, _, _ = minta_admin(siap, PINDAH, admin, _isi_pindah(admin, satu, a, b))
    assert kode == 409
    assert _kelompok_anak(satu) == [a] and _kelompok_anak(dua) == [b]   # penempatan lama tidak ikut terhapus


def test_pindah_isian_asing_csrf_salah_dan_non_admin(siap, admin):
    a, b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    assert minta_admin(siap, PINDAH, admin, {**_isi_pindah(admin, satu, a, b), "order_id": satu})[0] == 400
    assert minta_admin(siap, PINDAH, admin, {**_isi_pindah(admin, satu, a, b), "csrf": "salah"})[0] == 403
    assert _kelompok_anak(satu) == [a]
    assert minta_mentah(siap, PINDAH, None, {})[:2] == minta_mentah(siap, TAK_ADA, None, {})[:2]


def test_pindah_order_private_ditolak(siap, admin):
    a, b = _dua(siap, admin)
    privat = _aktif("private", 1, 1)
    data = _token(admin, "jadwal_pindah", {"order_id": privat, "kelompok_id": a, "target_revisi": "x"})
    data["kelompok_id"] = b
    assert minta_admin(siap, PINDAH, admin, data)[0] in (400, 404, 409)
    assert _jumlah("jadwal_penempatan") == 0


# --- render -------------------------------------------------------------------------------------

def test_tab_anggota_memuat_form_pindah_tanpa_kelompok_asal_dan_kelompok_penuh(siap, admin):
    a, b = _dua(siap, admin)
    c = _buat_kelompok(siap, admin, nama="Mini C Penuh", kuota=1, tanggal="2026-11-26")
    satu, dua = _aktif("mini", 1, 1), _aktif("mini", 2, 2)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303 and _tempat_mini(siap, admin, dua, c)[0] == 303
    kode, isi, _ = minta_admin(siap, "%s?id=%s&tab=anggota" % (KELOMPOK, a), admin)
    assert kode == 200 and 'action="%s"' % PINDAH in isi
    pilihan = re.findall(r'<option value="(klp_[0-9a-f]{32})">', isi)
    assert pilihan == [b]


def test_tab_anggota_tanpa_kelompok_lain_menampilkan_catatan_bukan_form(siap, admin):
    a = _buat_kelompok(siap, admin, nama="Mini Tunggal")
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    _, isi, _ = minta_admin(siap, "%s?id=%s&tab=anggota" % (KELOMPOK, a), admin)
    assert ui.COPY_PINDAH_KOSONG in isi and 'action="%s"' % PINDAH not in isi


def test_token_pindah_per_anggota_mengikat_versi_penempatan(siap, admin):
    a, b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    _, isi, _ = minta_admin(siap, "%s?id=%s&tab=anggota" % (KELOMPOK, a), admin)
    data = {k: re.search(r'name="%s" value="([^"]+)"' % k, isi.split(PINDAH, 1)[1]).group(1)
            for k in ("csrf", "tinjauan")}
    data["kelompok_id"] = b
    assert minta_admin(siap, PINDAH, admin, data)[0] == 303 and _kelompok_anak(satu) == [b]


def _entri(urutan, oid, ditempatkan=False):
    return EntriAdmin(urutan, oid, "2026-11-29T02:00:00", None if ditempatkan else urutan, ditempatkan)


def _kel(kid, nama, terisi, kuota, berikut="2026-12-08T02:00:00"):
    return {"id": kid, "nama": nama, "terisi": terisi, "kuota": kuota, "berikut": berikut, "terbuka": True,
            "mulai_awal": "2026-12-08T02:00:00", "terakhir": "2027-01-01T02:00:00"}


def test_tab_tunggu_menawarkan_tempatkan_hanya_untuk_entri_antre_dan_kelompok_berkursi():
    oid1, oid2 = "ord_" + "1" * 32, "ord_" + "2" * 32
    tokens = {"hapus_tunggu": {}, "tempatkan_tunggu": {1: {"csrf": "c", "tinjauan": "t"}, 2: {"csrf": "c", "tinjauan": "t"}}}
    lain = [_kel("klp_" + "a" * 32, "Mini Lega", 1, 5), _kel("klp_" + "b" * 32, "Mini Penuh", 5, 5)]
    entri = (_entri(1, oid1), _entri(2, oid2, ditempatkan=True))
    isi = ui.blok_tunggu(entri, {}, tokens["tempatkan_tunggu"], lain)
    assert isi.count('action="/admin/kelas/penempatan"') == 1
    assert "Mini Lega" in isi and "Mini Penuh" not in isi and ui.COPY_TEMPATKAN_CATATAN in isi


def test_tab_tunggu_tanpa_token_tampil_seperti_semula():
    isi = ui.blok_tunggu((_entri(1, "ord_" + "1" * 32),), {})
    assert 'action="/admin/kelas/penempatan"' not in isi and ui.COPY_TEMPATKAN_CATATAN not in isi


def test_versi_penempatan_membaca_dibuat_per_order(siap, admin):
    a, _b = _dua(siap, admin)
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    import admin_http
    with js.buka(admin_http._path_admin()) as kon:
        assert jadwal_mini_aksi.versi_penempatan(kon, a) == {satu: _versi(satu)}
