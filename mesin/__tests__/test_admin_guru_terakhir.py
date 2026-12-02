"""Kolom "Terakhir mengajar" di daftar Guru admin: tanggal dari pertemuan SELESAI (bukan login), baca-saja.

Data sintetis. Jadwal contoh = dua guru (A: Mini Alfa + Private Beta; B: Mini Beta + Private Delta).
"""
from __future__ import annotations

import pytest

import admin_guru_baca as B
import admin_guru_rumah_pages as pages
import admin_guru_terakhir as terakhir
import admin_store
import auth
import guru_izin
import guru_pertemuan_aturan as aturan_p
import jadwal_private_dasar as dsr
import jadwal_store as js
import lembaga_store
from cek_http_kit import AKUN_A, AKUN_B, AKUN_ADMIN, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_jadwal_http import jadwal  # noqa: F401

KINI_JAUH = "2030-01-01T00:00:00"


@pytest.fixture(autouse=True)
def berkas_izin(tmp_path, monkeypatch):
    monkeypatch.setenv(dsr.ENV_BERKAS_DB, str(tmp_path / "jadwal-private-uji.db"))


def _id(akun) -> str:
    return auth.cari_akun(akun[0])["id_akun"]


def _sesi(guru_id: str):
    """[(id, mulai, menit, dibatalkan)] pertemuan milik guru lewat kelompok atau penempatan, urut mulai."""
    with js.buka(admin_store.BAWAAN) as kon:
        baris = kon.execute(
            "SELECT s.id, s.mulai, s.menit, s.dibatalkan FROM jadwal_pertemuan s "
            "LEFT JOIN jadwal_kelompok k ON k.id = s.kelompok_id "
            "LEFT JOIN jadwal_penempatan p ON p.order_id = s.order_id "
            "WHERE COALESCE(k.guru_id, p.guru_id) = ? ORDER BY s.mulai", (guru_id,)).fetchall()
    return [(int(r[0]), r[1], int(r[2]), int(r[3])) for r in baris]


def test_terakhir_adalah_pertemuan_selesai_terbaru_per_guru(server, jadwal):
    a, b = _id(AKUN_A), _id(AKUN_B)
    peta = terakhir.peta_terakhir_mengajar(admin_store.BAWAAN, KINI_JAUH)
    assert peta[a] == _sesi(a)[-1][1] and peta[b] == _sesi(b)[-1][1]


def test_belum_ada_pertemuan_selesai_hasilnya_kosong(server, jadwal):
    assert terakhir.peta_terakhir_mengajar(admin_store.BAWAAN, "2000-01-01T00:00:00") == {}


def test_pertemuan_yang_sedang_berlangsung_belum_dihitung_selesai(server, jadwal):
    a = _id(AKUN_A)
    sesi = _sesi(a)
    pid, mulai, menit, _ = sesi[1]
    tengah = aturan_p._ke_baku(aturan_p._ke_datetime(mulai) + (aturan_p._ke_datetime(aturan_p.selesai(mulai, menit)) - aturan_p._ke_datetime(mulai)) / 2)
    peta = terakhir.peta_terakhir_mengajar(admin_store.BAWAAN, tengah)
    assert peta[a] == sesi[0][1]  # sesi ke-2 sudah mulai tetapi belum selesai: yang terakhir tetap sesi ke-1
    sesudah = terakhir.peta_terakhir_mengajar(admin_store.BAWAAN, aturan_p.selesai(mulai, menit))
    assert sesudah[a] == mulai  # tepat saat selesai = selesai


def test_pertemuan_dibatalkan_tidak_dihitung(server, jadwal):
    a = _id(AKUN_A)
    sesi = _sesi(a)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kon.execute("UPDATE jadwal_pertemuan SET dibatalkan=1 WHERE id=?", (sesi[-1][0],))
        kon.commit()
    peta = terakhir.peta_terakhir_mengajar(admin_store.BAWAAN, KINI_JAUH)
    assert peta[a] == sesi[-2][1]


def test_guru_pengganti_mendapat_pertemuan_itu_dan_guru_asal_tidak(server, jadwal, jam):
    a, b = _id(AKUN_A), _id(AKUN_B)
    sesi_a, sesi_b = _sesi(a), _sesi(b)
    terakhir_a, terakhir_b_sebelum = sesi_a[-1], terakhir.peta_terakhir_mengajar(admin_store.BAWAAN, KINI_JAUH)[b]
    # pertemuan terakhir A diganti ke guru B (ganti guru admin berlaku selalu)
    guru_izin.tetapkan_pengganti(terakhir_a[0], izin_id=None, cara=guru_izin.CARA_GANTI_GURU,
                                 guru_id=b, oleh="admin-uji", kini="2026-11-20T00:00:00")
    peta = terakhir.peta_terakhir_mengajar(admin_store.BAWAAN, KINI_JAUH)
    assert peta[a] == sesi_a[-2][1]
    assert peta[b] == max(terakhir_b_sebelum, terakhir_a[1])


def test_tanggal_wib_menyeberang_tengah_malam_dan_menolak_teks_cacat():
    assert terakhir.tanggal_wib("2026-11-21T20:00:00") == "22 Nov 2026"  # 20.00 UTC = 03.00 WIB esok
    assert terakhir.tanggal_wib("2026-11-21T02:00:00") == "21 Nov 2026"
    assert terakhir.tanggal_wib("bukan-tanggal") == "" and terakhir.tanggal_wib(None) == ""


def test_galat_baca_jadwal_menjadi_bendera_gagal_bukan_kosong(tmp_path):
    import sqlite3
    sqlite3.connect(tmp_path / "kosong.db").close()  # DB ada tetapi jadwal belum dipasang
    assert B._peta_terakhir(tmp_path / "kosong.db", KINI_JAUH) == ({}, True)
    assert B._peta_terakhir(tmp_path / "tidak-ada.db", KINI_JAUH) == ({}, True)


def test_peta_tidak_bergantung_pada_login_atau_aktivitas(server, jadwal):
    # Dibaca dari jadwal saja: tidak ada akun yang pernah login di fixture ini, namun guru berjadwal tetap punya tanggal.
    assert terakhir.peta_terakhir_mengajar(admin_store.BAWAAN, KINI_JAUH)[_id(AKUN_A)]


# --- render dan integrasi daftar ------------------------------------------------------------------

def _baris(**tambahan) -> B.BarisGuru:
    dasar = dict(id_akun="akun_" + "e" * 32, pengguna="Guru Sintetis", asal="admin", lembaga=None, peran_lembaga=None,
                 kelas=None, jumlah_anak=0, jadwal=None, jadwal_menunggu=False, sinyal=None, aktivitas_terakhir=None)
    return B.BarisGuru(**{**dasar, **tambahan})


def _halaman(baris, **tambahan) -> B.HalamanGuru:
    return B.HalamanGuru((baris,), "semua", (("semua", 1),), 1, 0, True, **tambahan)


def test_render_menampilkan_kolom_dan_tanggal_wib():
    isi = pages.render_daftar(_halaman(_baris(terakhir_mengajar="2026-11-21T20:00:00")))
    assert '<th scope="col">Terakhir mengajar</th>' in isi
    assert '<td data-l="Terakhir mengajar">22 Nov 2026</td>' in isi


def test_render_belum_pernah_dan_gagal_baca_dibedakan():
    belum = pages.render_daftar(_halaman(_baris()))
    assert '<td data-l="Terakhir mengajar"><span class="admin-redup">Belum pernah</span></td>' in belum
    gagal = pages.render_daftar(_halaman(_baris(), gagal_terakhir=True))
    assert "Belum pernah" not in gagal and pages.COPY_TANPA_TERAKHIR in gagal


def test_daftar_guru_admin_menampilkan_tanggal_dari_jadwal(server, jadwal, jam):
    with server.buka() as kon:
        lembaga_store.buat_lembaga(kon, nama="Lembaga Sintetis", pemilik=AKUN_A[0])
    a = _id(AKUN_A)
    jam.nilai = "2026-11-27T00:00:00"  # jam uji: pertemuan setelahnya belum selesai
    kini = jam.nilai
    selesai = [m for _, m, menit, _ in _sesi(a) if aturan_p.selesai(m, menit) <= kini]
    harap = terakhir.tanggal_wib(selesai[-1]) if selesai else "Belum pernah"
    kode, isi, _ = server.minta("/admin?section=guru", auth=AKUN_ADMIN)
    assert kode == 200 and "Terakhir mengajar" in isi
    baris_a = next(x for x in isi.split("<tr>")[1:] if "<td" in x and AKUN_A[0] in x)
    assert harap in baris_a.split('data-l="Terakhir mengajar">', 1)[1].split("</td>", 1)[0]
