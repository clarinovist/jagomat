"""Kenop honor: anak Mini Class yang izin tetap dihitung honornya (bawaan Tidak).

Keputusan Pemilik 7 Des 2026. Private tidak berubah; tidak hadir tanpa kabar tetap tidak dibayar. Kenop hanya tampil
di Aturan les sebagai pil Ya/Tidak, tidak di halaman Sakelar fitur. Data sintetis (fixture dari test_guru_honor).
"""
from __future__ import annotations

import re

import pytest

import admin_http
import admin_sakelar_http
import admin_security
import admin_sakelar_pages as ui_sakelar
import admin_store
import auth
import database
import guru_catatan_dasar as cat_dasar
import guru_honor_dasar as hd
import guru_honor_hitung as hitung
import guru_pertemuan_aturan as aturan_p
import guru_pertemuan_dasar as dasar
import jadwal_store as js
import kelas_store as ks
import pengaturan_les as pl
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A, AKUN_ADMIN, SANDI_ADMIN, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import buat_murid, kidup, kmati, minta_mentah  # noqa: F401
from test_guru_honor import _nominal_tagihan, berkas_ekstra, honor_hidup, jadwal  # noqa: F401

KINI = "2026-11-26T10:00:00"
PERIODE = "2026-11"
RUTE_LES = "/admin/kelas/pengaturan-les"
KUNCI = pl.KUNCI_HONOR_MINI_IZIN
KALIMAT_TIDAK_DIHITUNG = "anak Mini Class yang izin tidak dihitung."
KALIMAT_DIHITUNG = "anak Mini Class yang izin tetap dihitung."


def _set_kenop(nilai: bool) -> None:
    """Catat kenop lewat penulis resmi (append-only) ke latihan.db sintetis milik tes ini."""
    database.siapkan(database.BAWAAN)
    with database.buka(database.BAWAAN) as kon:
        pl.simpan(kon, {KUNCI: pl.ke_teks(nilai)}, "admin-uji", KINI)


def _guru_a() -> str:
    return auth.cari_akun(AKUN_A[0])["id_akun"]


def _siswa_id(order_id: str) -> int:
    with ks.buka(admin_store.BAWAAN) as kon_k:
        return int(kon_k.execute("SELECT siswa_id FROM kelas_order WHERE id=?", (order_id,)).fetchone()[0])


def _sesi_mini(jadwal) -> dict:
    with js.buka(admin_store.BAWAAN) as kon_j:
        return kon_j.execute(
            "SELECT id, ke, mulai FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY mulai LIMIT 1",
            (jadwal["kid_a"],),
        ).fetchone()


def _sesi_private(jadwal) -> dict:
    with js.buka(admin_store.BAWAAN) as kon_j:
        return kon_j.execute(
            "SELECT id, ke, mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai LIMIT 1",
            (jadwal["ord_beta"],),
        ).fetchone()


def _catat_sesi(sesi, kunci_awal: str, order_id: str, status: str, guru_id: str) -> None:
    """Jurnal kehadiran dan catatan terkirim untuk satu sesi, seperti yang dicatat guru."""
    pid, ke, mulai = int(sesi["id"]), int(sesi["ke"]), sesi["mulai"]
    kunci = aturan_p.kunci_pertemuan(kunci_awal, ke)
    topik = next(iter(aturan_p.daftar_topik_jurnal()))
    dasar.catat(kunci=kunci, pertemuan_id=pid, mulai=mulai, topik=topik,
                hadir={order_id: status}, oleh=guru_id, peran="guru", pada=KINI)
    cat_dasar.catat(cat_dasar.bentuk_baris(
        pertemuan_ref=kunci, mulai=mulai, pertemuan_ke=ke, guru_akun=guru_id,
        materi=["Geometri"], catatan_anak_ortu={_siswa_id(order_id): "Aktif di kelas"},
        catatan_kelompok=None, status="terkirim", dibuat=KINI))


def _catat_mini(jadwal, status: str) -> None:
    """Sesi Mini Class (Mini Alfa) yang hanya punya satu anak, kehadirannya `status`."""
    _catat_sesi(_sesi_mini(jadwal), jadwal["kid_a"], jadwal["ord_alfa"], status, _guru_a())


def _catat_private(jadwal, status: str) -> None:
    _catat_sesi(_sesi_private(jadwal), jadwal["ord_beta"], jadwal["ord_beta"], status, _guru_a())


def _honor_guru_a() -> dict:
    with js.buka(admin_store.BAWAAN) as kon_j, ks.buka(admin_store.BAWAAN) as kon_k:
        return hitung.hitung_guru(kon_j, kon_k, _guru_a(), PERIODE)


@pytest.mark.parametrize("status, jenis, kenop, hasil", [
    ("hadir", "mini", False, "hadir"),
    ("hadir", "private", False, "hadir"),
    ("izin", "mini", False, None),
    ("izin", "mini", True, "izin"),
    ("izin", "private", True, None),
    ("tidak_hadir", "mini", True, None),
    (None, "mini", True, None),
])
def test_kehadiran_izin_hanya_dihitung_untuk_mini_saat_kenop_nyala(status, jenis, kenop, hasil):
    assert hitung._kehadiran_dihitung(status, jenis, kenop) == hasil


def test_bawaan_izin_mini_class_tidak_dihitung(server, jadwal, jam, honor_hidup):
    jam.nilai = KINI
    _catat_mini(jadwal, "izin")

    honor = _honor_guru_a()

    assert honor["total_rupiah"] == 0 and honor["jumlah_sesi"] == 0 and honor["rincian"] == []


def test_kenop_nyala_izin_mini_dihitung_dengan_tarif_sama_seperti_hadir(server, jadwal, jam, honor_hidup):
    jam.nilai = KINI
    _set_kenop(True)
    _catat_mini(jadwal, "izin")
    nominal = _nominal_tagihan(jadwal["ord_alfa"])

    honor = _honor_guru_a()

    assert honor["total_rupiah"] == ((nominal // hitung.JUMLAH_SESI_PAKET) * hd.PERSEN_MINI_BAWAAN) // 100
    assert honor["jumlah_sesi"] == 1
    assert honor["rincian"][0]["izin_dihitung"] == 1 and honor["rincian"][0]["hadir_count"] == 0


def test_kenop_nyala_tidak_hadir_tetap_tidak_dibayar(server, jadwal, jam, honor_hidup):
    jam.nilai = KINI
    _set_kenop(True)
    _catat_mini(jadwal, "tidak_hadir")

    honor = _honor_guru_a()

    assert honor["total_rupiah"] == 0 and honor["jumlah_sesi"] == 0


def test_kenop_nyala_private_izin_tetap_tidak_dibayar(server, jadwal, jam, honor_hidup):
    jam.nilai = KINI
    _set_kenop(True)
    _catat_private(jadwal, "izin")

    honor = _honor_guru_a()

    assert honor["total_rupiah"] == 0 and honor["jumlah_sesi"] == 0


def test_sesi_mini_semua_anak_izin_dihitung_hanya_saat_kenop_nyala(server, jadwal, jam, honor_hidup):
    jam.nilai = KINI
    _catat_mini(jadwal, "izin")
    assert _honor_guru_a()["jumlah_sesi"] == 0

    _set_kenop(True)
    assert _honor_guru_a()["jumlah_sesi"] == 1

    _set_kenop(False)
    assert _honor_guru_a()["jumlah_sesi"] == 0


def test_halaman_honor_guru_mengikuti_kenop(server, jadwal, jam, honor_hidup):
    jam.nilai = KINI

    kode, isi, _ = server.minta("/guru/honor?periode=%s" % PERIODE, auth=AKUN_A)
    assert kode == 200 and KALIMAT_TIDAK_DIHITUNG in isi and KALIMAT_DIHITUNG not in isi

    _set_kenop(True)
    kode, isi, _ = server.minta("/guru/honor?periode=%s" % PERIODE, auth=AKUN_A)
    assert kode == 200 and KALIMAT_DIHITUNG in isi and KALIMAT_TIDAK_DIHITUNG not in isi


def _token_les(cookie, sandi: str = SANDI_ADMIN) -> dict:
    akun = auth.cari_akun(AKUN_ADMIN[0])
    isi = {"target_id": "pengaturan", "target_revisi": pl.revisi()}
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, "pengaturan_les_simpan", isi),
            "reauth": sandi}


def _isian_les(nilai: str) -> dict:
    dasar_isian = {kunci: pl.ke_teks(data[1]) for kunci, data in pl.DEFINISI.items()}
    return {**dasar_isian, KUNCI: nilai}


def test_aturan_les_simpan_kenop_dengan_sandi_csrf_dan_tinjauan(kidup):
    cookie = login_admin(kidup)

    kode, _isi, _ = minta_admin(kidup, RUTE_LES, cookie, {**_token_les(cookie), **_isian_les("1")})

    assert kode == 303
    assert pl.nilai(KUNCI) is True


def test_aturan_les_tanpa_sandi_tidak_menyimpan_kenop(kidup):
    cookie = login_admin(kidup)

    kode, _isi, _ = minta_admin(kidup, RUTE_LES, cookie, {**_token_les(cookie, sandi=""), **_isian_les("1")})

    assert kode == 403
    assert pl.nilai(KUNCI) is False


def test_aturan_les_non_admin_mendapat_404_identik(kidup):
    anak = buat_murid(kidup, "murid-kenop", "Anak Kenop")
    acuan = minta_mentah(kidup, "/admin/tidak-ada-sama-sekali", anak.akun)

    kode, isi, _ = minta_mentah(kidup, RUTE_LES, anak.akun)

    assert (kode, isi) == (acuan[0], acuan[1])


def test_kenop_tampil_sekali_sebagai_pil_di_aturan_les_dan_tidak_di_sakelar(kidup):
    cookie = login_admin(kidup)

    kode_sakelar, sakelar, _ = minta_admin(kidup, "/admin/sakelar", cookie)
    kode_les, les, _ = minta_admin(kidup, RUTE_LES, cookie)

    assert kode_sakelar == 200 and KUNCI not in sakelar
    assert kode_les == 200
    assert les.count('id="aturan-honor-mini-class"') == 1
    assert len(re.findall(r'<input type="radio" name="%s"' % KUNCI, les)) == 2
    assert 'type="hidden" name="%s"' % KUNCI not in les


def test_sakelar_tidak_menulis_kenop():
    assert KUNCI not in ui_sakelar.KUNCI_LES
    assert KUNCI not in {nama for nama, _revisi, _aktif in admin_sakelar_http._item_les(1, pl.semua())}

def test_aturan_les_kenop_tanpa_csrf_atau_tinjauan_sah_ditolak_tanpa_tulis(kidup):
    cookie = login_admin(kidup)
    tanpa_csrf = {**_token_les(cookie), **_isian_les("1")}
    tanpa_csrf.pop("csrf")
    tinjauan_palsu = {**_token_les(cookie), **_isian_les("1"), "tinjauan": "tinjauan-palsu"}

    kode_tanpa_csrf, _isi, _ = minta_admin(kidup, RUTE_LES, cookie, tanpa_csrf)
    kode_tinjauan, _isi, _ = minta_admin(kidup, RUTE_LES, cookie, tinjauan_palsu)

    assert kode_tanpa_csrf in (400, 403)
    assert kode_tinjauan == 403
    assert pl.nilai(KUNCI) is False


def test_aturan_les_kenop_dari_non_admin_404_identik_dan_tanpa_tulis(kidup):
    anak = buat_murid(kidup, "murid-kenop-post", "Anak Kenop Post")
    kiriman = {**_isian_les("1"), "csrf": "csrf-palsu", "tinjauan": "tinjauan-palsu", "reauth": SANDI_ADMIN}
    acuan = minta_mentah(kidup, "/admin/tidak-ada-sama-sekali", anak.akun, data=kiriman)

    kode, isi, _ = minta_mentah(kidup, RUTE_LES, anak.akun, data=kiriman)

    assert (kode, isi) == (acuan[0], acuan[1])
    assert pl.nilai(KUNCI) is False
