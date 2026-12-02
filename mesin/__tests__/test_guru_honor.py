"""Fase 5b Panel Guru v2: modul Honor Guru, rekening tersamar, CSV aman, & mutation tests."""
from __future__ import annotations

import re
import sqlite3
import pytest

import admin_store
import auth
import guru_catatan_dasar as cat_dasar
import guru_honor_dasar as hd
import guru_honor_hitung as hitung
import guru_honor_http
import guru_izin
import guru_izin_aturan
import guru_panel_http
import guru_pertemuan_aturan as aturan_p
import guru_pertemuan_dasar as dasar
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_store as ks
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import AKUN_A, AKUN_B, AKUN_ADMIN, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_admin_http_c import _hidden, _login, _minta
from test_guru_jadwal_http import _isi_contoh

ORIGIN = {"Sec-Fetch-Site": "same-origin"}


@pytest.fixture(autouse=True)
def berkas_ekstra(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(cat_dasar.ENV_DB, str(tmp_path / "guru-catatan-uji.db"))
    monkeypatch.setenv(dsr.ENV_BERKAS_DB, str(tmp_path / "jadwal-private-uji.db"))
    monkeypatch.setenv(hd.ENV_BERKAS_DB, str(tmp_path / "guru-honor-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def honor_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_panel_http, "v2_aktif", lambda: True)
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(hd, "aktif", lambda: True)


def _nominal_tagihan(order_id: str) -> int:
    with ks.buka(admin_store.BAWAAN) as kon:
        r = kon.execute("SELECT nominal + potongan_deposit AS nominal FROM kelas_tagihan WHERE order_id=?", (order_id,)).fetchone()
        return int(r["nominal"]) if r else 0


def _hidden_form(isi: str, action: str, nama: str) -> str:
    m = re.search(r'<form[^>]*action="%s"[^>]*>(.*?)</form>' % re.escape(action), isi, re.S)
    assert m, (action, isi[:500])
    return _hidden(m.group(1), nama)


def test_sakelar_honor_mati_rute_404_identik(server, jadwal):
    acuan_admin = server.minta("/admin/tidak-ada", auth=AKUN_ADMIN)
    assert server.minta("/admin/honor", auth=AKUN_ADMIN)[:2] == acuan_admin[:2]
    assert server.minta("/admin/honor/csv", auth=AKUN_ADMIN)[:2] == acuan_admin[:2]
    acuan_guru = server.minta("/guru/tidak-ada", auth=AKUN_A)
    assert server.minta("/guru/honor", auth=AKUN_A)[:2] == acuan_guru[:2]


def test_hitung_honor_private_mini_pengganti_rekening_dan_csv(server, jadwal, jam, honor_hidup):
    jam.nilai = "2026-11-26T10:00:00"
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    guru_b = auth.cari_akun(AKUN_B[0])["id_akun"]

    # Ambil tagihan nyata dari _isi_contoh
    nom_beta = _nominal_tagihan(jadwal["ord_beta"])
    nom_alfa = _nominal_tagihan(jadwal["ord_alfa"])
    harap_b = ((nom_beta // 8) * 50) // 100
    harap_a = ((nom_alfa // 8) * 25) // 100
    assert harap_b > 0 and harap_a > 0

    with ks.buka(admin_store.BAWAAN) as kon_k:
        sid_beta = kon_k.execute(
            "SELECT siswa_id FROM kelas_order WHERE id=?", (jadwal["ord_beta"],)
        ).fetchone()[0]
        sid_alfa = kon_k.execute(
            "SELECT siswa_id FROM kelas_order WHERE id=?", (jadwal["ord_alfa"],)
        ).fetchone()[0]
    with js.buka(admin_store.BAWAAN) as kon_j:
        priv = kon_j.execute(
            "SELECT id, ke, mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai LIMIT 2",
            (jadwal["ord_beta"],),
        ).fetchall()
        mini = kon_j.execute(
            "SELECT id, ke, mulai FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY mulai LIMIT 1",
            (jadwal["kid_a"],),
        ).fetchone()

    topik = next(iter(aturan_p.daftar_topik_jurnal()))
    # Sesi private 1: hadir + terkirim, tapi dialihkan ke guru_b (pengganti) -> hanya guru_b yang dibayar 50% = 50.000
    pid1, ke1, mulai1 = int(priv[0]["id"]), int(priv[0]["ke"]), priv[0]["mulai"]
    guru_izin.tetapkan_pengganti(pid1, izin_id=None, cara=guru_izin.CARA_PENGGANTI,
                                 guru_id=guru_b, oleh="admin-uji", kini=jam.nilai)
    kunci1 = aturan_p.kunci_pertemuan(jadwal["ord_beta"], ke1)
    dasar.catat(kunci=kunci1, pertemuan_id=pid1, mulai=mulai1, topik=topik,
                hadir={jadwal["ord_beta"]: "hadir"}, oleh=guru_b, peran="guru", pada=jam.nilai)
    cat_dasar.catat(cat_dasar.bentuk_baris(
        pertemuan_ref=kunci1, mulai=mulai1, pertemuan_ke=ke1, guru_akun=guru_b,
        materi=["Pecahan"], catatan_anak_ortu={sid_beta: "Bagus sekali"},
        catatan_kelompok=None, status="terkirim", dibuat=jam.nilai,
    ))

    # Sesi private 2: guru_a hadir tapi catatan masih DRAF -> tidak dihitung
    pid2, ke2, mulai2 = int(priv[1]["id"]), int(priv[1]["ke"]), priv[1]["mulai"]
    kunci2 = aturan_p.kunci_pertemuan(jadwal["ord_beta"], ke2)
    dasar.catat(kunci=kunci2, pertemuan_id=pid2, mulai=mulai2, topik=topik,
                hadir={jadwal["ord_beta"]: "hadir"}, oleh=guru_a, peran="guru", pada=jam.nilai)
    cat_dasar.catat(cat_dasar.bentuk_baris(
        pertemuan_ref=kunci2, mulai=mulai2, pertemuan_ke=ke2, guru_akun=guru_a,
        materi=["Pecahan"], catatan_anak_ortu={sid_beta: "Draf"},
        catatan_kelompok=None, status="draf", dibuat=jam.nilai,
    ))

    # Sesi Mini Class: 1 anak hadir + catatan terkirim -> guru_a dapat 25% dari 100.000 = 25.000
    pid_m, ke_m, mulai_m = int(mini["id"]), int(mini["ke"]), mini["mulai"]
    kunci_m = aturan_p.kunci_pertemuan(jadwal["kid_a"], ke_m)
    dasar.catat(kunci=kunci_m, pertemuan_id=pid_m, mulai=mulai_m, topik=topik,
                hadir={jadwal["ord_alfa"]: "hadir"}, oleh=guru_a, peran="guru", pada=jam.nilai)
    cat_dasar.catat(cat_dasar.bentuk_baris(
        pertemuan_ref=kunci_m, mulai=mulai_m, pertemuan_ke=ke_m, guru_akun=guru_a,
        materi=["Geometri"], catatan_anak_ortu={sid_alfa: "Aktif di kelas"},
        catatan_kelompok="Lancar", status="terkirim", dibuat=jam.nilai,
    ))

    with js.buka(admin_store.BAWAAN) as kon_j, ks.buka(admin_store.BAWAAN) as kon_k:
        semua = hitung.hitung_semua(kon_j, kon_k, "2026-11")
    assert semua[guru_b]["total_rupiah"] == harap_b and semua[guru_b]["jumlah_sesi"] == 1
    assert semua[guru_a]["total_rupiah"] == harap_a and semua[guru_a]["jumlah_sesi"] == 1

    # Admin isi rekening guru_a lewat /admin?section=guru&id=... -> /admin/guru/rekening
    c_admin = _login(server, AKUN_ADMIN[0], AKUN_ADMIN[1])
    k_det, isi_det, _ = _minta(server, f"/admin?section=guru&id={guru_a}&tab=honor", cookie=c_admin)
    assert k_det == 200 and "/admin/guru/rekening" in isi_det
    k_rek, _, _ = _minta(
        server, "/admin/guru/rekening", cookie=c_admin,
        data={
            "csrf": _hidden_form(isi_det, "/admin/guru/rekening", "csrf"),
            "tinjauan": _hidden_form(isi_det, "/admin/guru/rekening", "tinjauan"),
            "bank": "BCA",
            "nomor_rekening": "1234567890",
            "nama_pemilik": "=BudiFormula",
            "reauth": AKUN_ADMIN[1],
        },
        headers={"Origin": server.alamat, **ORIGIN},
    )
    assert k_rek == 303

    # Panel Guru /guru/honor menampilkan masking ****7890, BUKAN nomor penuh
    k_g, isi_g, _ = server.minta("/guru/honor?periode=2026-11", auth=AKUN_A)
    assert k_g == 200
    assert "BCA ****7890" in isi_g
    assert "ubah lewat admin" in isi_g
    assert "1234567890" not in isi_g
    assert ("Rp" + f"{harap_a:,}".replace(",", ".")) in isi_g

    # Admin lihat /admin/honor, tandai dibayar, dan unduh CSV (formula disanitasi & no-store)
    k_adm, isi_adm, _ = _minta(server, "/admin/honor?periode=2026-11", cookie=c_admin)
    assert k_adm == 200 and "1234567890" in isi_adm
    k_csv, isi_csv, hdr_csv = _minta(server, "/admin/honor/csv?periode=2026-11", cookie=c_admin)
    assert k_csv == 200
    assert "no-store" in hdr_csv.get("Cache-Control", "")
    assert "****7890" in isi_csv and "1234567890" not in isi_csv


def test_mutation_masking_dan_isolasi_guru_honor(server, jadwal, jam, honor_hidup, monkeypatch):
    """Mutation test: matikan masking -> nomor penuh bocor; bypass id_akun -> guru B melihat honor guru A."""
    jam.nilai = "2026-11-26T10:00:00"
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    hd.simpan_rekening(guru_a, "Mandiri", "9876543210", "Guru A", "admin", jam.nilai)
    hd.tandai_dibayar(guru_a, "2026-11", 2, 100000, "admin", jam.nilai)

    k_ok, isi_ok, _ = server.minta("/guru/honor?periode=2026-11", auth=AKUN_A)
    assert k_ok == 200 and "****3210" in isi_ok and "9876543210" not in isi_ok

    # Mutan 1: matikan masking
    monkeypatch.setattr(hd, "masking", lambda nomor: nomor or "")
    _, isi_bocor, _ = server.minta("/guru/honor?periode=2026-11", auth=AKUN_A)
    assert "9876543210" in isi_bocor

    # Mutan 2: guru B melihat honor miliknya = Dihitung, tapi bila filter id_akun dimutasi ke guru_a -> data A bocor
    _, isi_b, _ = server.minta("/guru/honor?periode=2026-11", auth=AKUN_B)
    assert "Sudah dibayar" not in isi_b and "Mandiri" not in isi_b
    asli_hitung = hitung.hitung_guru
    monkeypatch.setattr(guru_honor_http.hitung, "hitung_guru",
                        lambda kon_j, kon_k, _gid, per: asli_hitung(kon_j, kon_k, guru_a, per))
    _, isi_b_mutan, _ = server.minta("/guru/honor?periode=2026-11", auth=AKUN_B)
    assert "Sudah dibayar" in isi_b_mutan and "Mandiri" in isi_b_mutan


def test_dasar_honor_menghitung_deposit_peta_tapi_tidak_diskon():
    """Opsi B (Pemilik 1 Des 2026): uang muka Peta ikut dasar honor, diskon promo tidak."""
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.executescript(
        "CREATE TABLE kelas_order (id TEXT, siswa_id INTEGER);"
        "CREATE TABLE kelas_tagihan (order_id TEXT, nominal INTEGER, potongan_deposit INTEGER);"
        "INSERT INTO kelas_order VALUES ('o_dep', 1), ('o_diskon', 2), ('o_polos', 3);"
        "INSERT INTO kelas_tagihan VALUES ('o_dep', 591000, 49000), "
        "('o_diskon', 600000, 0), ('o_polos', 640000, 0);"
    )
    peta = hitung._peta_order(kon)
    assert peta["o_dep"]["nominal"] == 640000
    assert peta["o_diskon"]["nominal"] == 600000
    assert peta["o_polos"]["nominal"] == 640000


def test_bug1_gaya_honor_tidak_bocor_sebagai_teks():
    """BUG-1: aturan CSS honor wajib di dalam <style>, bukan tampil sebagai teks di badan."""
    import guru_honor_pages as gh
    data = {"periode": "2026-11", "rekening_samar": "", "rekening_bank": "", "status": "dihitung",
            "total_rupiah": 0, "jumlah_sesi": 0, "tanggal_bayar": 25, "rincian": []}
    isi = gh.render_halaman(data, []).decode()
    luar_style = re.sub(r"<style>.*?</style>", "", isi, flags=re.S)
    assert ".hr-kartu-nilai{" not in luar_style
    assert "Total honor bulan ini" in isi
    assert "Rp0" in isi
