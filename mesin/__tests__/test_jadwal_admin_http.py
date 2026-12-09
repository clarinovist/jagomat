"""Admin jadwal lewat HTTP nyata: kelompok, penempatan, kuota, sesi, dan palang akses."""
from __future__ import annotations

import html
import http.cookies
import sqlite3
import json
import re
from datetime import datetime, timedelta

import pytest

import admin_http
import admin_security
import admin_store
import auth
import database
import jadwal_admin_baca
import jadwal_admin_http as ah
import jadwal_dasar as jd
import kelas_kit
import pesanan_alur as alur
import pesanan
import schema_jadwal
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN, minta_mentah
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401

DAFTAR = "/admin/kelas"
KELOMPOK = "/admin/kelas/kelompok"
PENEMPATAN = "/admin/kelas/penempatan"
LEPAS = "/admin/kelas/penempatan/lepas"
PERTEMUAN = "/admin/kelas/pertemuan"
BATAL = "/admin/kelas/pertemuan/batal"
DETAIL = "/admin/kelas/verifikasi"
TAK_ADA = "/admin/tidak-ada"
TAUTAN = "https://zoom.us/j/123456789"
TAUTAN_MEET = "https://meet.google.com/abc-defg-hij"


@pytest.fixture()
def siap(kidup):  # noqa: F811
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    return kidup


@pytest.fixture()
def admin(siap):
    return login_admin(siap)


def _token(cookie, aksi, isi):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, aksi, isi)}


def _guru() -> str:
    return auth.cari_akun("guru-b")["id_akun"]


def _buat_kelompok(server, cookie, *, kuota=5, nama="Mini A", tanggal="2026-11-24", jam="09:00",
                   lokasi=TAUTAN) -> str:
    data = _token(cookie, "jadwal_kelompok_buat", {"section": "kelas_belajar"})
    data.update({"nama": nama, "lokasi": lokasi, "guru_id": _guru(), "kuota": str(kuota),
                 "tanggal": tanggal, "jam": jam})
    kode, _, tajuk = minta_admin(server, KELOMPOK, cookie, data)
    assert kode == 303, kode
    return tajuk["Location"].split("id=")[1]


def _aktif(paket="mini", siswa=1, n=1) -> str:
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return kelas_kit.lunas(kon, siswa, paket, n=n).order_id


def _tempat_mini(server, cookie, order_id, kid):
    data = _token(cookie, "jadwal_tempatkan", {"order_id": order_id})
    data["kelompok_id"] = kid
    return minta_admin(server, PENEMPATAN, cookie, data)


def _versi(order_id: str) -> str:
    return _baris("SELECT dibuat FROM jadwal_penempatan WHERE order_id=?", (order_id,))[0]["dibuat"]


def _token_lepas(cookie, order_id):
    return _token(cookie, "jadwal_lepas", {"order_id": order_id, "target_revisi": _versi(order_id)})


def _baris(sql, args=()):
    from kelas_http_kit import baca_admin
    return baca_admin(sql, args)


def test_non_admin_404_identik_untuk_semua_rute_jadwal(siap):
    for jalur in (KELOMPOK + "?id=" + jd.id_kelompok_baru(), PENEMPATAN, LEPAS, PERTEMUAN, BATAL):
        acuan = minta_mentah(siap, TAK_ADA, None, {} if jalur != KELOMPOK else None)[:2]
        uji = minta_mentah(siap, jalur, None, {} if jalur != KELOMPOK else None)[:2]
        assert uji == acuan


def test_daftar_menampilkan_kelompok_form_dan_guru(siap, admin):
    kid = _buat_kelompok(siap, admin, kuota=3)
    kode, isi, _ = minta_admin(siap, DAFTAR, admin)
    assert kode == 200
    assert 'href="/admin/kelas?buat=1"' in isi and "Mini A" in isi
    assert "guru-b" in isi and "0/3" in isi
    assert kid in isi


def test_buat_kelompok_lewat_http_menulis_delapan_sesi(siap, admin):
    kid = _buat_kelompok(siap, admin)
    assert len(_baris("SELECT * FROM jadwal_kelompok WHERE id=?", (kid,))) == 1
    assert _baris("SELECT * FROM jadwal_pertemuan WHERE kelompok_id=?", (kid,))[0]["mulai"] == "2026-11-24T02:00:00"
    assert len(_baris("SELECT * FROM jadwal_pertemuan WHERE kelompok_id=?", (kid,))) == 8
    kode, isi, _ = minta_admin(siap, "%s?id=%s" % (KELOMPOK, kid), admin)
    assert kode == 200 and "Delapan pertemuan" in isi and isi.count('action="/admin/kelas/pertemuan"') == 8


def test_buat_kelompok_isian_asing_dan_csrf_salah_ditolak_tanpa_tulis(siap, admin):
    data = _token(admin, "jadwal_kelompok_buat", {"section": "kelas_belajar"})
    data.update({"nama": "Mini", "lokasi": TAUTAN, "guru_id": _guru(), "kuota": "5",
                 "tanggal": "2026-11-24", "jam": "09:00", "order_id": "kor_" + "0" * 32})
    assert minta_admin(siap, KELOMPOK, admin, data)[0] == 400
    data.pop("order_id")
    data["csrf"] = "salah"
    assert minta_admin(siap, KELOMPOK, admin, data)[0] == 403
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_kelompok")[0]["n"] == 0


def test_tempatkan_mini_sampai_penuh_lewat_http(siap, admin):
    kid = _buat_kelompok(siap, admin, kuota=2)
    satu, dua, tiga = _aktif("mini", 1, 1), _aktif("mini", 2, 2), _aktif("mini", 3, 3)
    assert _tempat_mini(siap, admin, satu, kid)[0] == 303
    assert _tempat_mini(siap, admin, dua, kid)[0] == 303
    assert _tempat_mini(siap, admin, tiga, kid)[0] == 409
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan WHERE kelompok_id=?", (kid,))[0]["n"] == 2
    kode, isi, _ = minta_admin(siap, "%s?order=%s" % (DETAIL, satu), admin)
    assert kode == 200 and "Kelompok" in isi and "Lepas penempatan" in isi


def test_hanya_order_aktif_yang_tampil_form_penempatan(siap, admin):
    _buat_kelompok(siap, admin)
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        order = kelas_kit.tagih(kon, 1).order_id
    kode, isi, _ = minta_admin(siap, "%s?order=%s" % (DETAIL, order), admin)
    assert kode == 200 and "Jadwal bisa dibuat setelah bukti transfer disetujui" in isi
    assert "Tempatkan ke kelompok" not in isi


def test_private_lewat_http_sesi_bisa_diubah_dan_dibatalkan(siap, admin):
    order = _aktif("private")
    data = _token(admin, "jadwal_tempatkan", {"order_id": order})
    data.update({"guru_id": _guru(), "tanggal": "2026-11-25", "jam": "16:30"})
    assert minta_admin(siap, PENEMPATAN, admin, data)[0] == 303
    sesi = _baris("SELECT * FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke", (order,))
    assert len(sesi) == 8 and sesi[0]["mulai"] == "2026-11-25T09:30:00" and sesi[1]["mulai"] == "2026-11-28T09:30:00"
    pid = sesi[0]["id"]
    ubah = _token(admin, "jadwal_pertemuan_ubah", {"order_id": order})
    ubah.update({"pertemuan_id": str(pid), "tanggal": "2026-11-26", "jam": "17:00"})
    assert minta_admin(siap, PERTEMUAN, admin, ubah)[0] == 303
    assert _baris("SELECT mulai FROM jadwal_pertemuan WHERE id=?", (pid,))[0]["mulai"] == "2026-11-26T10:00:00"
    batal = _token(admin, "jadwal_pertemuan_batal", {"order_id": order})
    batal.update({"pertemuan_id": str(pid), "batal": "1"})
    assert minta_admin(siap, BATAL, admin, batal)[0] == 303
    assert _baris("SELECT dibatalkan FROM jadwal_pertemuan WHERE id=?", (pid,))[0]["dibatalkan"] == 1


def test_sesi_order_lain_tidak_bisa_diubah_dari_tinjauan_ini(siap, admin):
    order = _aktif("private")
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        lain = kelas_kit.lunas(kon, 2, "private", n=2)
        js = __import__("jadwal_store")
        js.tempatkan(kon, "admin_sintetis", lain.order_id, guru_id=_guru(), tanggal="2026-11-25",
                     jam="16:30", sekarang=kelas_kit.SESUDAH_UPLOAD)
    sesi_lain = _baris("SELECT id FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke", (lain.order_id,))[0]["id"]
    ubah = _token(admin, "jadwal_pertemuan_ubah", {"order_id": order})
    ubah.update({"pertemuan_id": str(sesi_lain), "tanggal": "2026-11-26", "jam": "17:00"})
    assert minta_admin(siap, PERTEMUAN, admin, ubah)[0] == 404
    assert _baris("SELECT mulai FROM jadwal_pertemuan WHERE id=?", (sesi_lain,))[0]["mulai"] == "2026-11-25T09:30:00"


def test_lepas_membebaskan_kuota_dan_menghapus_sesi_private(siap, admin):
    kid = _buat_kelompok(siap, admin, kuota=1)
    mini = _aktif("mini")
    assert _tempat_mini(siap, admin, mini, kid)[0] == 303
    data = _token_lepas(admin, mini)
    assert minta_admin(siap, LEPAS, admin, data)[0] == 303
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan WHERE order_id=?", (mini,))[0]["n"] == 0
    lain = _aktif("mini", 2, 2)
    assert _tempat_mini(siap, admin, lain, kid)[0] == 303
    privat = _aktif("private", 3, 3)
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        __import__("jadwal_store").tempatkan(kon, "admin_sintetis", privat, guru_id=_guru(),
                                             tanggal="2026-11-25", jam="16:30",
                                             sekarang=kelas_kit.SESUDAH_UPLOAD)
    lepas = _token_lepas(admin, privat)
    assert minta_admin(siap, LEPAS, admin, lepas)[0] == 303
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_pertemuan WHERE order_id=?", (privat,))[0]["n"] == 0


def test_lepas_private_setelah_pertemuan_mulai_ditolak_409_tanpa_efek(siap, admin, jam):  # noqa: F811
    privat = _aktif("private", 3, 3)
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        __import__("jadwal_store").tempatkan(kon, "admin_sintetis", privat, guru_id=_guru(),
                                             tanggal="2026-11-25", jam="16:30",
                                             sekarang=kelas_kit.SESUDAH_UPLOAD)
    jam.maju_jam(72)                                     # sekarang sesudah pertemuan pertama
    lepas = _token(admin, "jadwal_lepas", {"order_id": privat})
    kode, isi, _ = minta_admin(siap, LEPAS, admin, lepas)
    assert kode == 409 and "sudah mulai berlangsung" in isi
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan WHERE order_id=?", (privat,))[0]["n"] == 1
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_pertemuan WHERE order_id=?", (privat,))[0]["n"] == 8


def test_kuota_tidak_boleh_turun_di_bawah_anggota_lewat_http(siap, admin):
    kid = _buat_kelompok(siap, admin, kuota=2)
    for n in (1, 2):
        assert _tempat_mini(siap, admin, _aktif("mini", n, n), kid)[0] == 303
    data = _token(admin, "jadwal_kelompok_ubah", {"kelompok_id": kid})
    data.update({"nama": "Mini A", "lokasi": TAUTAN, "guru_id": _guru(), "kuota": "1"})
    assert minta_admin(siap, KELOMPOK + "/ubah", admin, data)[0] == 409
    assert _baris("SELECT kuota FROM jadwal_kelompok WHERE id=?", (kid,))[0]["kuota"] == 2


def test_sakelar_paket_mati_admin_jadwal_tetap_terbuka(siap, admin, monkeypatch):
    monkeypatch.delenv("PAKET_BELAJAR", raising=False)
    _buat_kelompok(siap, admin)
    kode, isi, _ = minta_admin(siap, DAFTAR + "?buat=1", admin)
    assert kode == 200 and "Buat kelompok Mini" in isi


def test_private_melewati_akses_lewat_http_ditolak_tanpa_tulis(siap, admin):
    order = _aktif("private")                                  # akses berakhir 20 Des 16.30 WIB
    data = _token(admin, "jadwal_tempatkan", {"order_id": order})
    data.update({"guru_id": _guru(), "tanggal": "2026-11-26", "jam": "16:31"})   # ke-8 lewat 1 menit
    assert minta_admin(siap, PENEMPATAN, admin, data)[0] == 400
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan WHERE order_id=?", (order,))[0]["n"] == 0
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_pertemuan WHERE order_id=?", (order,))[0]["n"] == 0


def test_ubah_pertemuan_private_melewati_akses_lewat_http_ditolak(siap, admin):
    order = _aktif("private")
    data = _token(admin, "jadwal_tempatkan", {"order_id": order})
    data.update({"guru_id": _guru(), "tanggal": "2026-11-25", "jam": "16:30"})
    assert minta_admin(siap, PENEMPATAN, admin, data)[0] == 303
    sesi = _baris("SELECT id,mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke", (order,))[7]
    ubah = _token(admin, "jadwal_pertemuan_ubah", {"order_id": order})
    ubah.update({"pertemuan_id": str(sesi["id"]), "tanggal": "2026-12-21", "jam": "09:00"})
    assert minta_admin(siap, PERTEMUAN, admin, ubah)[0] == 400
    assert _baris("SELECT mulai FROM jadwal_pertemuan WHERE id=?", (sesi["id"],))[0]["mulai"] == sesi["mulai"]


def test_klik_ganda_buat_kelompok_ditolak_409_tanpa_kembaran(siap, admin):
    _buat_kelompok(siap, admin)
    data = _token(admin, "jadwal_kelompok_buat", {"section": "kelas_belajar"})
    data.update({"nama": "mini a", "lokasi": TAUTAN, "guru_id": _guru(), "kuota": "5",
                 "tanggal": "2026-11-24", "jam": "09:00"})
    assert minta_admin(siap, KELOMPOK, admin, data)[0] == 409
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_kelompok")[0]["n"] == 1
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_pertemuan")[0]["n"] == 8


def test_kelompok_selesai_tidak_muncul_di_dropdown_dan_ditolak_http(siap, admin, jam):
    selesai = _buat_kelompok(siap, admin, nama="Sudah Selesai")                       # 24 Nov .. 18 Des
    _buat_kelompok(siap, admin, nama="Belum Mulai", tanggal="2026-12-19")             # belum ada pertemuan mulai
    order = _aktif("mini")
    jam.nilai = "2026-12-19T00:00:00"                                                  # kelompok pertama selesai
    kode, isi, _ = minta_admin(siap, "%s?order=%s" % (DETAIL, order), admin)
    assert kode == 200 and "Belum Mulai" in isi and "Sudah Selesai" not in isi
    assert _tempat_mini(siap, admin, order, selesai)[0] == 409
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan")[0]["n"] == 0


def test_tombol_aktifkan_di_halaman_kelompok_tanpa_gaya_bahaya(siap, admin):
    kid = _buat_kelompok(siap, admin)
    pid = _baris("SELECT id FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY ke", (kid,))[0]["id"]
    batal = _token(admin, "jadwal_pertemuan_batal", {"kelompok_id": kid})
    batal.update({"pertemuan_id": str(pid), "batal": "1"})
    assert minta_admin(siap, BATAL, admin, batal)[0] == 303
    _, isi, _ = minta_admin(siap, "%s?id=%s" % (KELOMPOK, kid), admin)
    assert '<button class="admin-tombol" type="submit">Aktifkan</button>' in isi
    assert isi.count('<button class="admin-tombol admin-bahaya" type="submit">Batalkan</button>') == 7
    assert isi.count('class="admin-aksi-sesi-baris"') == 8


def test_guru_map_melewati_akun_tanpa_id_dan_halaman_kelas_tetap_terbuka(siap, admin, monkeypatch):
    asli = auth.muat_akun
    rusak = [{"peran": "guru", "pengguna": "tanpa-id"}, {"peran": "guru", "pengguna": "id-kosong", "id_akun": ""}]
    monkeypatch.setattr(auth, "muat_akun", lambda path=None: list(asli(path)) + rusak)
    from jadwal_admin_http import guru_map
    peta = guru_map()
    assert "tanpa-id" not in peta.values() and "id-kosong" not in peta.values()
    assert _guru() in peta
    assert minta_admin(siap, DAFTAR, admin)[0] == 200


# --- lepas anti-putar-ulang dan penutupan pendaftaran ------------------------------------------

def _form_lepas_dari_halaman(server, cookie, order_id) -> dict:
    kode, isi, _ = minta_admin(server, "%s?order=%s" % (DETAIL, order_id), cookie)
    assert kode == 200
    form = re.search(r'<form method="post" action="/admin/kelas/penempatan/lepas"[^>]*>(.*?)</form>', isi, re.S)
    assert form is not None
    return {nama: html.unescape(nilai)
            for nama, nilai in re.findall(r'name="(csrf|tinjauan)" value="([^"]*)"', form.group(1))}


def test_form_lepas_dari_halaman_segar_berhasil(siap, admin):
    kid = _buat_kelompok(siap, admin)
    mini = _aktif("mini")
    assert _tempat_mini(siap, admin, mini, kid)[0] == 303
    form = _form_lepas_dari_halaman(siap, admin, mini)
    assert set(form) == {"csrf", "tinjauan"}
    assert minta_admin(siap, LEPAS, admin, form)[0] == 303
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan WHERE order_id=?", (mini,))[0]["n"] == 0


def test_form_lepas_lama_tidak_bisa_diputar_ulang_setelah_ditempatkan_ulang(siap, admin, jam):  # noqa: F811
    kid = _buat_kelompok(siap, admin)
    mini = _aktif("mini")
    assert _tempat_mini(siap, admin, mini, kid)[0] == 303
    form_lama = _form_lepas_dari_halaman(siap, admin, mini)
    assert minta_admin(siap, LEPAS, admin, _token_lepas(admin, mini))[0] == 303      # dilepas lewat form lain
    jam.maju_jam(1)
    assert _tempat_mini(siap, admin, mini, kid)[0] == 303                             # ditempatkan ulang
    baru = _versi(mini)
    kode, isi, _ = minta_admin(siap, LEPAS, admin, form_lama)
    assert kode == 409 and "muat ulang" in isi.lower()
    assert _versi(mini) == baru                                                       # tidak ada efek
    form_baru = _form_lepas_dari_halaman(siap, admin, mini)
    assert minta_admin(siap, LEPAS, admin, form_baru)[0] == 303


def test_tinjauan_lepas_tanpa_versi_ditolak_409_tanpa_efek(siap, admin):
    kid = _buat_kelompok(siap, admin)
    mini = _aktif("mini")
    assert _tempat_mini(siap, admin, mini, kid)[0] == 303
    lama = _token(admin, "jadwal_lepas", {"order_id": mini})                          # bentuk lama, tanpa versi
    assert minta_admin(siap, LEPAS, admin, lama)[0] == 409
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan WHERE order_id=?", (mini,))[0]["n"] == 1


def test_pendaftaran_kelompok_ditutup_setelah_dua_pertemuan_mulai_lewat_http(siap, admin, jam):  # noqa: F811
    kid = _buat_kelompok(siap, admin, nama="Mini Tutup")             # 24 Nov, 27 Nov, ... 09.00 WIB
    satu, dua = _aktif("mini", 1, 1), _aktif("mini", 2, 2)
    jam.nilai = "2026-11-25T00:00:00"                                # satu pertemuan sudah mulai
    assert _tempat_mini(siap, admin, satu, kid)[0] == 303
    jam.nilai = "2026-11-27T03:00:00"                                # dua pertemuan sudah mulai
    kode, isi, _ = minta_admin(siap, "%s?order=%s" % (DETAIL, dua), admin)
    assert kode == 200 and "Mini Tutup" not in isi and "Tempatkan ke kelompok" not in isi
    assert _tempat_mini(siap, admin, dua, kid)[0] == 409
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan WHERE kelompok_id=?", (kid,))[0]["n"] == 1


def test_bentrok_guru_tampil_sebagai_peringatan_dan_penyimpanan_tidak_diblokir(siap, admin):
    kid = _buat_kelompok(siap, admin, nama="Mini Bentrok", tanggal="2026-11-24")
    order = _aktif("private", 3, 3)
    data = _token(admin, "jadwal_tempatkan", {"order_id": order})
    data.update({"guru_id": _guru(), "tanggal": "2026-11-24", "jam": "09:30"})     # guru sama, overlap
    assert minta_admin(siap, PENEMPATAN, admin, data)[0] == 303                      # tetap tersimpan
    _, daftar, _ = minta_admin(siap, DAFTAR, admin)
    assert "Bentrok jadwal guru:" in daftar
    _, detail, _ = minta_admin(siap, "%s?id=%s" % (KELOMPOK, kid), admin)
    assert "Bentrok dengan jadwal guru lain" in detail
    _, order_halaman, _ = minta_admin(siap, "%s?order=%s" % (DETAIL, order), admin)
    assert "Bentrok dengan jadwal guru lain" in order_halaman


# --- tautan meeting Mini Class (keputusan Pemilik 25 Nov 2026: tanpa lokasi fisik) ----------------

TAUTAN_TOLAK = ("http://zoom.us/j/1", "javascript:alert(1)", "https://evil.example/j/1",
                "https://zoom.us.evil.com/j/1", "https://meet.google.com", "Ruang 1")


def _isi_buat(admin, lokasi: str, nama: str = "Mini Tautan") -> dict:
    data = _token(admin, "jadwal_kelompok_buat", {"section": "kelas_belajar"})
    data.update({"nama": nama, "lokasi": lokasi, "guru_id": _guru(), "kuota": "5",
                 "tanggal": "2026-11-24", "jam": "09:00"})
    return data


def test_buat_kelompok_tautan_sah_tersimpan_lewat_http(siap, admin):
    kid = _buat_kelompok(siap, admin, lokasi=TAUTAN_MEET)
    assert _baris("SELECT lokasi FROM jadwal_kelompok WHERE id=?", (kid,))[0]["lokasi"] == TAUTAN_MEET


@pytest.mark.parametrize("lokasi", TAUTAN_TOLAK)
def test_buat_kelompok_tautan_tidak_sah_ditolak_tanpa_efek_tulis(siap, admin, lokasi):
    kode, isi, _ = minta_admin(siap, KELOMPOK, admin, _isi_buat(admin, lokasi))
    assert kode == 400 and ah.COPY_ISIAN in isi
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_kelompok")[0]["n"] == 0
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_pertemuan")[0]["n"] == 0


def test_ubah_kelompok_tautan_tidak_sah_ditolak_tanpa_ubah_data(siap, admin):
    kid = _buat_kelompok(siap, admin)
    data = _token(admin, "jadwal_kelompok_ubah", {"kelompok_id": kid})
    data.update({"nama": "Mini Baru", "lokasi": "javascript:alert(1)", "guru_id": _guru(), "kuota": "5"})
    kode, isi, _ = minta_admin(siap, KELOMPOK + "/ubah", admin, data)
    assert kode == 400 and ah.COPY_ISIAN in isi
    baris = _baris("SELECT nama,lokasi FROM jadwal_kelompok WHERE id=?", (kid,))[0]
    assert baris["nama"] == "Mini A" and baris["lokasi"] == TAUTAN


def test_ubah_kelompok_tautan_sah_tersimpan_lewat_http(siap, admin):
    kid = _buat_kelompok(siap, admin)
    data = _token(admin, "jadwal_kelompok_ubah", {"kelompok_id": kid})
    data.update({"nama": "Mini A", "lokasi": TAUTAN_MEET, "guru_id": _guru(), "kuota": "5"})
    assert minta_admin(siap, KELOMPOK + "/ubah", admin, data)[0] == 303
    assert _baris("SELECT lokasi FROM jadwal_kelompok WHERE id=?", (kid,))[0]["lokasi"] == TAUTAN_MEET


def test_halaman_admin_memuat_isian_tautan_zoom_atau_meet(siap, admin):
    kid = _buat_kelompok(siap, admin)
    for jalur in (DAFTAR + "?buat=1", "%s?id=%s" % (KELOMPOK, kid)):
        kode, isi, _ = minta_admin(siap, jalur, admin)
        assert kode == 200
        assert "Tautan Zoom atau Google Meet" in isi
        assert "<label>Lokasi<input" not in isi
        assert re.search(r'<input[^>]*type="url"[^>]*name="lokasi"', isi)


def test_guru_map_menyaring_akun_orang_tua_lama(siap):
    """Regresi #6: akun orang tua alur lama tidak muncul di dropdown guru Jadwal."""
    import json
    auth.tambah_akun("ortu-jadwal", "sandi-ortu-jadwal-123", "guru")
    id_ortu = auth.cari_akun("ortu-jadwal")["id_akun"]
    mentah = auth.muat_sandi()
    mentah.setdefault("operasi_registrasi", {})["op_lama_j"] = {
        "hasil_kode": "teacher_created", "hasil_id": id_ortu,
    }
    mentah.setdefault("registrasi_profil", {})["op_lama_j"] = {"nama": "Anak Jadwal"}
    auth.BERKAS_SANDI.write_text(json.dumps(mentah), encoding="utf-8")
    peta = ah.guru_map()
    assert _guru() in peta
    assert id_ortu not in peta


def test_layar_buat_kelompok_lewat_get_buat_satu(siap, admin):
    """Mockup 7 Des: layar buat penuh dibuka dengan GET ?buat=1 dan memuat form POST yang sama."""
    kode, isi, _ = minta_admin(siap, DAFTAR + "?buat=1", admin)
    assert kode == 200 and "Buat kelompok Mini" in isi
    assert 'action="%s"' % KELOMPOK in isi and 'name="kuota"' in isi


def test_buat_bernilai_tidak_dikenal_ditolak_404(siap, admin):
    kode, _, _ = minta_admin(siap, DAFTAR + "?buat=ya", admin)
    assert kode == 404


def test_layar_buat_memuat_jam_sibuk_guru_dari_sesi_tersimpan(siap, admin):
    """Pratinjau Buat kelompok: jam sibuk guru dibaca dari sesi tersimpan (skema asli) dan memuat pertemuan baru."""
    hari = datetime.strptime(alur.waktu_sekarang()[:10], "%Y-%m-%d") + timedelta(days=14)
    tanggal = hari.strftime("%Y-%m-%d")
    _buat_kelompok(siap, admin, tanggal=tanggal, jam="09:00")
    kode, isi, _ = minta_admin(siap, DAFTAR + "?buat=1", admin)
    assert kode == 200 and 'data-sibuk="' in isi
    peta = json.loads(html.unescape(re.search(r'data-sibuk="([^"]*)"', isi).group(1)))
    assert tanggal + "T02:00:00" in [mulai for mulai, _selesai in peta[_guru()]]



def _pasang_kelas_anak(kelas_per_anak) -> list:
    """Siswa sintetis di DB belajar dengan kelas sekolah masing-masing; mengembalikan id siswa berurutan."""
    database.siapkan(database.BAWAAN)
    with database.buka() as kon:
        ids = [database.tambah_siswa(kon, "Anak Sintetis %d" % kelas, pemilik="guru") for kelas in kelas_per_anak]
        kon.executemany("INSERT INTO profil_belajar(siswa_id, kelas_sekolah, revisi) VALUES (?, ?, 1)",
                        list(zip(ids, kelas_per_anak)))
    return ids


def _mini_berdua(server, cookie, kid, siswa_ids) -> None:
    for n, siswa in enumerate(siswa_ids, start=1):
        kode, _, _ = _tempat_mini(server, cookie, _aktif(siswa=siswa, n=n), kid)
        assert kode == 303, kode


def _buat_kelompok_ada_anggota(server, cookie, siswa_ids) -> str:
    kid = _buat_kelompok(server, cookie, kuota=5, nama="Mini A")
    _mini_berdua(server, cookie, kid, siswa_ids)
    return kid


def test_daftar_menampilkan_rentang_kelas_anggota_di_bawah_nama_kelompok(siap, admin):
    # Arrange: dua anggota kelas 4 dan 5 di kelompok yang sama
    siswa = _pasang_kelas_anak([4, 5])
    kid = _buat_kelompok_ada_anggota(siap, admin, siswa)

    # Act
    kode, isi, _ = minta_admin(siap, DAFTAR, admin)

    # Assert
    assert kode == 200
    assert 'Mini A</a><small class="admin-kelompok-kecil">kelas 4–5</small>' in isi
    assert kid in isi


def test_galat_baca_kelas_anggota_tetap_menampilkan_daftar_tanpa_baris_kelas(siap, admin, tmp_path, monkeypatch, caplog):
    # Arrange: anggota sudah ditempatkan, lalu DB belajar tidak bisa dibuka saat membaca kelas
    siswa = _pasang_kelas_anak([4, 5])
    kid = _buat_kelompok_ada_anggota(siap, admin, siswa)
    monkeypatch.setattr(database, "BAWAAN", tmp_path / "tidak-ada" / "latihan.db")

    # Act
    kode, isi, _ = minta_admin(siap, DAFTAR, admin)

    # Assert
    assert kode == 200
    assert "Mini A" in isi and kid in isi
    assert 'admin-kelompok-kecil">kelas' not in isi
    assert any("tidak terbaca" in r.getMessage() for r in caplog.records)


def test_galat_baca_anggota_kelompok_tetap_menampilkan_daftar_tanpa_baris_kelas(siap, admin, monkeypatch, caplog):
    # Arrange
    siswa = _pasang_kelas_anak([4, 5])
    kid = _buat_kelompok_ada_anggota(siap, admin, siswa)

    def anggota_gagal(kon, kelompok_ids):
        raise sqlite3.OperationalError("uji: penempatan tidak terbaca")

    monkeypatch.setattr(jadwal_admin_baca, "siswa_per_kelompok", anggota_gagal)

    # Act
    kode, isi, _ = minta_admin(siap, DAFTAR, admin)

    # Assert
    assert kode == 200
    assert "Mini A" in isi and kid in isi
    assert 'admin-kelompok-kecil">kelas' not in isi
    assert any("tidak terbaca" in r.getMessage() for r in caplog.records)
