"""Pengaturan les admin: sakelar fitur + angka aturan (DB temp, data sintetis)."""
from __future__ import annotations

import pytest

import admin_http
import admin_security
import auth
import cek_ulang_aturan
import database
import funnel_flag
import guru_izin_aturan
import guru_jadwal_tetap_aturan
import guru_murid_http
import guru_panel_http
import guru_tugas_aturan
import laju_masuk
import lencana_les
import masuk_kelas
import orang_tua_http
import paket_belajar_gate
import pengaturan_les as pl
import pengaturan_les_admin_http as ui_les
import pengganti_cek
import pesanan_dasar
import tugas_anak_baca as tab
import ulangi_http
import wa_antrean
import wa_antrean_aturan
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN
from kelas_http_kit import buat_murid, jam, kidup, kmati, minta_mentah, server  # noqa: F401

KINI = "2026-12-20T03:00:00"
RUTE = "/admin/kelas/pengaturan-les"
GERBANG_PERMANEN = {
    "Ruang Anak les": guru_tugas_aturan.guru_tugas_aktif, "cek ulang": cek_ulang_aturan.aktif,
    "antrean WA": wa_antrean_aturan.aktif, "jadwal tetap": guru_jadwal_tetap_aturan.guru_jadwal_tetap_aktif,
    "izin guru": guru_izin_aturan.aktif, "profil murid": guru_murid_http.aktif, "Panel Guru": guru_panel_http.aktif,
    "laporan lengkap": orang_tua_http.laporan_lengkap_aktif, "ulangi soal": ulangi_http.aktif,
}


@pytest.fixture()
def db(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


def _isian(**ubah):
    dasar = {k: pl.ke_teks(d[1]) for k, d in pl.DEFINISI.items()}
    return {**dasar, **ubah}


def test_bawaan_tanpa_tabel_dan_tanpa_berkas(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "BAWAAN", tmp_path / "tidak-ada.db")
    atur = pl.semua()
    assert atur["honor_guru_aktif"] is False and atur["bintang_tiga_persen"] == 85 and atur["menit_buka_kelas"] == 10
    assert not (tmp_path / "tidak-ada.db").exists()


def test_validasi_isian():
    assert pl.ubah_nilai("honor_guru_aktif", "0") is False and pl.ubah_nilai("jendela_wa_hari", " 7 ") == 7
    for kunci, salah in (("honor_guru_aktif", "ya"), ("jendela_wa_hari", "0"), ("jendela_wa_hari", "61"),
                         ("menit_buka_kelas", "-1"), ("menit_buka_kelas", "1e1"), ("bintang_tiga_persen", "101"),
                         ("nama_lencana_rajin", "ab"), ("nama_lencana_rajin", "<b>x</b>"), ("asing", "1")):
        with pytest.raises(pl.PengaturanTidakSah):
            pl.ubah_nilai(kunci, salah)


def test_simpan_hanya_yang_berubah_append_only_dan_ambang_konsisten(db):
    with database.buka(db) as kon:
        assert pl.simpan(kon, _isian(), "akun_admin", KINI) == 0 and kon.execute(
            "SELECT 1 FROM sqlite_master WHERE name='pengaturan_les'").fetchone() is None
        assert pl.simpan(kon, _isian(jendela_wa_hari="7", honor_guru_aktif="1"), "akun_admin", KINI) == 2
        assert pl.simpan(kon, _isian(jendela_wa_hari="7", honor_guru_aktif="1"), "akun_admin", KINI) == 0
        with pytest.raises(pl.PengaturanTidakSah):
            pl.simpan(kon, _isian(bintang_dua_persen="90"), "akun_admin", KINI)
        with pytest.raises(pl.PengaturanTidakSah):
            pl.simpan(kon, {**_isian(), "asing": "1"}, "akun_admin", KINI)
        assert kon.execute("SELECT COUNT(*) FROM pengaturan_les").fetchone()[0] == 2


def test_nilai_tersimpan_rusak_kembali_ke_bawaan(db):
    with database.buka(db) as kon:
        kon.execute(pl.DDL)
        kon.execute("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES ('menit_buka_kelas', '999', ?, 'x')",
                    (KINI,))
    assert pl.semua()["menit_buka_kelas"] == 10


def test_baris_sakelar_ganti_paket_lama_diabaikan_dan_tidak_merusak_pembacaan(db):
    """Kunci dihapus 2 Des 2026 (K-C = i); baris lama di tabel append-only tidak boleh membocor atau merusak semua()."""
    assert "ganti_paket_status_aktif" not in pl.DEFINISI
    with database.buka(db) as kon:
        kon.execute(pl.DDL)
        kon.execute("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES "
                    "('ganti_paket_status_aktif', '1', ?, 'x')", (KINI,))
    atur = pl.semua()
    assert "ganti_paket_status_aktif" not in atur
    assert atur["menit_buka_kelas"] == 10 and atur["honor_guru_aktif"] is False


def test_baris_sakelar_panel_v2_lama_diabaikan_dan_simpan_kunci_lain_tetap_jalan(db):
    """Sakelar `panel_guru_v2_aktif` dihapus (P8c, 3 Des 2026); baris lamanya di tabel append-only tidak boleh
    merusak semua() maupun simpan() untuk kunci lain."""
    assert "panel_guru_v2_aktif" not in pl.DEFINISI
    with database.buka(db) as kon:
        kon.execute(pl.DDL)
        kon.execute("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES "
                    "('panel_guru_v2_aktif', '1', ?, 'x')", (KINI,))
    atur = pl.semua()
    assert "panel_guru_v2_aktif" not in atur
    assert atur["menit_buka_kelas"] == 10
    with database.buka(db) as kon:
        assert pl.simpan(kon, {"menit_buka_kelas": "15"}, "akun_admin", KINI) == 1
    assert pl.semua()["menit_buka_kelas"] == 15
    assert pl.nilai("menit_buka_kelas") == 15 and pl.nilai("honor_guru_aktif") is False


def test_sakelar_pensiun_yang_tersimpan_mati_tidak_mematikan_fiturnya(db, monkeypatch):
    """Sepuluh sakelar dijadikan permanen 15 Des 2026. Baris lamanya masih ada di DB produksi: baris "0" pun tidak boleh
    mematikan fitur, dan nama yang sama tidak boleh tersimpan lagi lewat form."""
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)   # cek ulang juga menunggu dua sakelar penjualan ini
    monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: True)
    with database.buka(db) as kon:
        kon.execute(pl.DDL)
        kon.executemany("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES (?, '0', ?, 'x')",
                        [(kunci, KINI) for kunci in pl.KUNCI_PENSIUN])
    assert len(pl.KUNCI_PENSIUN) == 10 and not set(pl.KUNCI_PENSIUN) & set(pl.semua())
    for nama, hidup in GERBANG_PERMANEN.items():
        assert hidup() is True, nama
    with database.buka(db) as kon:
        for kunci in pl.KUNCI_PENSIUN:
            with pytest.raises(pl.PengaturanTidakSah):
                pl.simpan(kon, {kunci: "1"}, "akun_admin", KINI)


def test_pengaturan_dipakai_fitur(db):
    with database.buka(db) as kon:
        pl.simpan(kon, _isian(bintang_tiga_persen="90", bintang_dua_persen="50", menit_buka_kelas="15", jendela_wa_hari="3",
                              nama_lencana_rajin="Bintang Kelas"), "akun_admin", KINI)
    assert tab.ambang_bintang() == (0.9, 0.5)
    assert tab.jumlah_bintang(17, 20, tab.ambang_bintang()) == 2 and tab.jumlah_bintang(10, 20, tab.ambang_bintang()) == 2
    assert masuk_kelas.menit_buka() == 15
    assert masuk_kelas.keadaan("2026-12-20T03:15:00", 60, "2026-12-20T03:00:00", masuk_kelas.menit_buka()).status == "buka"
    assert masuk_kelas.keadaan("2026-12-20T03:15:00", 60, "2026-12-20T03:00:00").status == "belum"
    assert wa_antrean.jendela_hari() == 3 and wa_antrean._batas(KINI) == "2026-12-17T03:00:00"
    assert lencana_les.nama("rajin") == "Bintang Kelas" and lencana_les.nama("tepat_waktu") == "Selalu Tepat Waktu"


# --- bobot Bintang guru (KP-32) ----------------------------------------------------------------

def test_bobot_bintang_bawaan_berjumlah_100_dan_terpisah_dari_bintang_tugas(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "BAWAAN", tmp_path / "tidak-ada.db")
    atur = pl.semua()
    bobot = pl.bobot_bintang(atur)
    assert bobot == {"hadir": 25, "izin": 15, "keluhan": 15, "pengganti": 10, "lapor": 15, "lanjut": 20}
    assert sum(bobot.values()) == 100
    assert atur["bintang_tiga_persen"] == 85 and atur["bintang_dua_persen"] == 60
    assert set(pl.KUNCI_BOBOT_BINTANG.values()).isdisjoint({"bintang_tiga_persen", "bintang_dua_persen"})


def test_bobot_bintang_simpan_berjumlah_100_berlaku_dan_hanya_yang_berubah_ditulis(db):
    with database.buka(db) as kon:
        assert pl.simpan(kon, _isian(bobot_bintang_hadir="5", bobot_bintang_lanjut="40"), "akun_admin", KINI) == 2
        assert pl.bobot_bintang(pl.semua(kon))["lanjut"] == 40 and pl.bobot_bintang(pl.semua(kon))["hadir"] == 5
        assert pl.simpan(kon, _isian(bobot_bintang_hadir="5", bobot_bintang_lanjut="40"), "akun_admin", KINI) == 0


@pytest.mark.parametrize("ubah", [
    {"bobot_bintang_hadir": "26"}, {"bobot_bintang_hadir": "24"},
    {"bobot_bintang_hadir": "0"},                                             # jumlah 75
    {"bobot_bintang_hadir": "100", "bobot_bintang_izin": "100"},              # tiap bobot sah, jumlah 285
])
def test_bobot_bintang_tidak_berjumlah_100_ditolak_tanpa_tulis(db, ubah):
    with database.buka(db) as kon:
        with pytest.raises(pl.PengaturanTidakSah):
            pl.simpan(kon, _isian(**ubah), "akun_admin", KINI)
        assert kon.execute("SELECT 1 FROM sqlite_master WHERE name='pengaturan_les'").fetchone() is None


@pytest.mark.parametrize("salah", ["101", "-1", "1e1", "", " ", "abc", "1000"])
def test_bobot_bintang_di_luar_batas_ditolak(salah):
    with pytest.raises(pl.PengaturanTidakSah):
        pl.ubah_nilai("bobot_bintang_hadir", salah)


def test_bobot_bintang_tersimpan_tidak_berjumlah_100_jatuh_ke_bawaan_tanpa_menyentuh_pengaturan_lain(db):
    with database.buka(db) as kon:
        pl.simpan(kon, _isian(jendela_wa_hari="7"), "akun_admin", KINI)
        kon.execute("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES ('bobot_bintang_hadir', '90', ?, 'x')",
                    (KINI,))
        atur = pl.semua(kon)
    assert pl.bobot_bintang(atur) == {"hadir": 25, "izin": 15, "keluhan": 15, "pengganti": 10, "lapor": 15, "lanjut": 20}
    assert atur["jendela_wa_hari"] == 7


# --- HTTP admin ---------------------------------------------------------------------------------

@pytest.fixture()
def siap(kidup):  # noqa: F811
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    return kidup


def _token(cookie, target="pengaturan", revisi=None, sandi=SANDI_ADMIN):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    isi = {"target_id": target, "target_revisi": pl.revisi() if revisi is None else revisi}
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, "pengaturan_les_simpan", isi),
            "reauth": sandi}


def _jumlah():
    with database.buka() as kon:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE name='pengaturan_les'").fetchone()
        return kon.execute("SELECT COUNT(*) FROM pengaturan_les").fetchone()[0] if ada else 0


def test_admin_mengubah_pengaturan_dan_mematikan_fitur_tanpa_rilis(siap):
    cookie = login_admin(siap)
    kode, isi, tajuk = minta_admin(siap, RUTE, cookie)
    # F12: halaman ini bernama Aturan les; sakelar Pengaturan les hanya field tersembunyi (pindah ke /admin/sakelar).
    assert kode == 200 and "Aturan les" in isi
    assert '<input type="hidden" name="honor_guru_aktif"' in isi and 'name="bintang_tiga_persen"' in isi
    assert 'href="/admin/sakelar"' in isi
    # F13: tautan honor hanya tampil bila modul honor hidup (bawaan: mati), supaya tidak ada tautan mati.
    assert 'href="/admin/honor"' not in isi and "Modul honor sedang mati" in isi
    assert "no-store" in tajuk.get("Cache-Control", "")
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(honor_guru_aktif="1")})
    assert kode == 303 and _jumlah() == 1 and minta_admin(siap, "/admin/honor", cookie)[0] == 200
    assert 'href="/admin/honor"' in minta_admin(siap, RUTE, cookie)[1]
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(honor_guru_aktif="0")})
    acuan = minta_admin(siap, "/admin/tidak-ada-sama-sekali", cookie)
    mati = minta_admin(siap, "/admin/honor", cookie)
    assert kode == 303 and mati[0] == 404 and mati[1] == acuan[1]
    assert minta_admin(siap, RUTE, cookie)[0] == 200          # halaman pengaturan tetap bisa dibuka untuk menyalakan lagi


def test_isian_buruk_tanpa_csrf_dan_bukan_admin_tanpa_tulis(siap):
    cookie = login_admin(siap)
    assert minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(jendela_wa_hari="99")})[0] == 400
    assert minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(), "lain": "1"})[0] == 400
    isian_kurang = _isian()
    isian_kurang.pop("menit_buka_kelas")
    assert minta_admin(siap, RUTE, cookie, {**_token(cookie), **isian_kurang})[0] == 400
    assert minta_admin(siap, RUTE, cookie, {**_token(cookie, "lain"), **_isian(menit_buka_kelas="5")})[0] == 403
    assert minta_admin(siap, RUTE, cookie, _isian(menit_buka_kelas="5"))[0] in (400, 403)
    acuan = minta_mentah(siap, "/admin/tidak-ada-sama-sekali", siap.a.akun)
    kode, isi, _ = minta_mentah(siap, RUTE, siap.a.akun)
    assert (kode, isi) == (acuan[0], acuan[1])
    assert _jumlah() == 0


_TOKEN_UJI = {"csrf": "csrf-uji", "tinjauan": "tinjauan-uji"}
_HONOR_UJI = {"id": 0, "persen_private": 50, "persen_mini": 25, "tanggal_bayar": 5}


def _halaman_uji(atur):
    return ui_les.halaman(atur, _TOKEN_UJI, aturan_honor=_HONOR_UJI, token_honor={"csrf": "c", "tinjauan": "t"},
                          honor_aktif=True)


def test_aturan_pengganti_membaca_isian_bukan_angka_tertulis():
    atur = {kunci: data[1] for kunci, data in pl.DEFINISI.items()}
    atur.update(jam_jawab_pengganti=7, jam_mendadak_pengganti=36)
    isi = _halaman_uji(atur)
    assert 'name="jam_jawab_pengganti" min="1" max="24" value="7"' in isi
    assert 'name="jam_mendadak_pengganti" min="1" max="72" value="36"' in isi


def test_aturan_pengganti_bawaan_tampil_sebagai_isian_sekali():
    isi = _halaman_uji({kunci: data[1] for kunci, data in pl.DEFINISI.items()})
    assert isi.count('name="jam_jawab_pengganti"') == 1 and isi.count('name="jam_mendadak_pengganti"') == 1
    assert 'name="jam_jawab_pengganti" min="1" max="24" value="%d"' % pengganti_cek.JAM_INGAT in isi
    assert 'name="jam_mendadak_pengganti" min="1" max="72" value="%d"' % pengganti_cek.JAM_MENDADAK in isi
    assert "<input" not in ui_les._tambahan_area("guru", {"pengganti_tawar_aktif": False})  # baca-saja: tidak ada isian

# --- sandi admin di Simpan aturan (N2: aksi berat, diminta setiap kali, tidak masuk jendela ingatan) ---

def _kiriman_menit(cookie, sandi=SANDI_ADMIN):
    """Kiriman yang mengubah angka; nilai sama dengan yang tersimpan tidak menulis apa pun dan tidak membuktikan guard."""
    return {**_token(cookie, sandi=sandi), **_isian(menit_buka_kelas="5")}


def test_halaman_aturan_les_meminta_sandi_admin(siap):
    cookie = login_admin(siap)
    kode, isi, _tajuk = minta_admin(siap, RUTE, cookie)
    assert kode == 200
    assert 'type="password" name="reauth"' in isi and "Sandi admin" in isi


def test_simpan_aturan_tanpa_sandi_ditolak_tanpa_tulis(siap):
    cookie = login_admin(siap)
    revisi = pl.revisi()
    assert minta_admin(siap, RUTE, cookie, _kiriman_menit(cookie, sandi=""))[0] == 403
    tanpa_kolom = _kiriman_menit(cookie)
    tanpa_kolom.pop("reauth")
    assert minta_admin(siap, RUTE, cookie, tanpa_kolom)[0] == 403
    assert _jumlah() == 0 and pl.revisi() == revisi and pl.semua()["menit_buka_kelas"] == 10


def test_simpan_aturan_sandi_salah_ditolak_dan_terhitung_pembatas(siap):
    cookie = login_admin(siap)
    for _ in range(laju_masuk.BATAS_GAGAL):
        assert minta_admin(siap, RUTE, cookie, _kiriman_menit(cookie, sandi="sandi-salah"))[0] == 403
    assert minta_admin(siap, RUTE, cookie, _kiriman_menit(cookie))[0] == 403  # sandi benar pun kini kena batas
    assert _jumlah() == 0 and pl.semua()["menit_buka_kelas"] == 10


def test_simpan_aturan_sandi_benar_tersimpan(siap):
    cookie = login_admin(siap)
    assert minta_admin(siap, RUTE, cookie, _kiriman_menit(cookie))[0] == 303
    assert _jumlah() == 1 and pl.semua()["menit_buka_kelas"] == 5


def test_simpan_aturan_tidak_memakai_jendela_ingatan(siap):
    cookie = login_admin(siap)
    assert minta_admin(siap, RUTE, cookie, _kiriman_menit(cookie))[0] == 303
    kiriman_kedua = {**_token(cookie, sandi=""), **_isian(menit_buka_kelas="7")}
    assert minta_admin(siap, RUTE, cookie, kiriman_kedua)[0] == 403  # kiriman kedua tetap minta sandi
    assert pl.semua()["menit_buka_kelas"] == 5


def test_simpan_aturan_gagal_baca_akun_ditolak_tanpa_tulis(siap, monkeypatch):
    cookie = login_admin(siap)

    def store_akun_rusak(*_args, **_kw):
        raise OSError("store akun tidak terbaca")

    monkeypatch.setattr(auth, "autentikasi", store_akun_rusak)
    assert minta_admin(siap, RUTE, cookie, _kiriman_menit(cookie))[0] == 503
    assert _jumlah() == 0 and pl.semua()["menit_buka_kelas"] == 10


def test_jam_pengganti_di_luar_batas_ditolak_tanpa_tulis(siap):
    cookie = login_admin(siap)
    revisi = pl.revisi()
    for kunci, salah in (("jam_jawab_pengganti", "0"), ("jam_jawab_pengganti", "25"),
                         ("jam_mendadak_pengganti", "0"), ("jam_mendadak_pengganti", "73")):
        assert minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(**{kunci: salah})})[0] == 400
    assert _jumlah() == 0 and pl.revisi() == revisi


def test_simpan_jam_pengganti_tersimpan_dan_dibaca_pengganti_cek(siap):
    cookie = login_admin(siap)
    kiriman = {**_token(cookie), **_isian(jam_jawab_pengganti="2", jam_mendadak_pengganti="6")}
    assert minta_admin(siap, RUTE, cookie, kiriman)[0] == 303
    assert _jumlah() == 2 and pengganti_cek.jam_ingat() == 2 and pengganti_cek.jam_mendadak() == 6


# --- kuota antrean pesanan Peta (Aturan les) ---------------------------------------------------

def test_kuota_antrean_peta_bawaan_batas_dan_ubah_nilai():
    jenis, bawaan, _label, batas = pl.DEFINISI["kuota_antrean_peta"]
    assert (jenis, bawaan, batas) == (pl.ANGKA, 100, (1, 999))
    assert bawaan == pesanan_dasar.KUOTA_ORDER
    assert pl.ubah_nilai("kuota_antrean_peta", "1") == 1 and pl.ubah_nilai("kuota_antrean_peta", "999") == 999
    for salah in ("0", "1000", "-1", "1.5", "", "x"):
        with pytest.raises(pl.PengaturanTidakSah):
            pl.ubah_nilai("kuota_antrean_peta", salah)


@pytest.mark.parametrize("tersimpan", ["0", "1000", "abc"])
def test_kuota_antrean_peta_tersimpan_tidak_sah_jatuh_ke_bawaan(db, tersimpan):
    with database.buka(db) as kon:
        kon.execute(pl.DDL)
        kon.execute("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES ('kuota_antrean_peta', ?, ?, 'x')",
                    (tersimpan, KINI))
    assert pl.semua()["kuota_antrean_peta"] == 100


def test_kuota_antrean_peta_tersimpan_berlaku_setelah_simpan(db):
    with database.buka(db) as kon:
        assert pl.simpan(kon, _isian(kuota_antrean_peta="250"), "akun_admin", KINI) == 1
    assert pl.semua()["kuota_antrean_peta"] == 250


def test_aturan_les_memuat_kuota_antrean_peta_di_area_peta(siap):
    cookie = login_admin(siap)
    kode, isi, _tajuk = minta_admin(siap, RUTE, cookie)
    assert kode == 200 and 'id="aturan-peta-kemampuan"' in isi
    assert 'name="kuota_antrean_peta" min="1" max="999" value="100"' in isi


def test_admin_menyimpan_kuota_antrean_peta_lewat_form(siap):
    cookie = login_admin(siap)
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(kuota_antrean_peta="250")})
    assert kode == 303
    assert pl.semua()["kuota_antrean_peta"] == 250
