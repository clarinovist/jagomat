"""Harga Latihan Harian bisa diatur admin (Pengaturan les): migrasi CHECK order, snapshot harga, validasi, halaman admin.

Keputusan Pemilik 30 Nov 2026. DB temp dan data sintetis; DB lama dibuat dengan DDL lama yang ditulis ulang di sini
(bukan diimpor dari kode), supaya tes tidak ikut berubah bila kode berubah.
"""
from __future__ import annotations

import sqlite3

import pytest

import admin_harga_baca
import admin_http
import admin_security
import auth
import database
import harga
import harga_aturan
import harga_validasi as hv
import harian_langganan_dasar as h
import harian_langganan_putusan as putusan
import harian_langganan_store as store
import harian_pages
import pengaturan_les as pl
import schema_harian_langganan as sk
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN
from kelas_http_kit import buat_murid, jam, kidup, kmati, minta_mentah, server  # noqa: F401

T0 = "2026-11-23T03:00:00"
KINI = "2026-12-20T03:00:00"
RUTE = "/admin/kelas/pengaturan-les"
ADMIN = "admin_sintetis"
TABEL_HARIAN = ("harian_order", "harian_tagihan", "harian_bukti", "harian_verifikasi", "harian_akses", "harian_bukti_hapus")
LAIN = {"private": 640_000, "mini": 300_000, "peta": 49_000}

# DDL LAMA harian_order (sebelum harga bisa diatur): pasangan (paket, rupiah) dikunci CHECK.
DDL_ORDER_LAMA = """
CREATE TABLE harian_order_lama (
    id TEXT PRIMARY KEY CHECK(length(id)=36 AND substr(id,1,4)='hor_' AND substr(id,5) NOT GLOB '*[^0-9a-f]*'),
    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE RESTRICT,
    paket TEXT NOT NULL CHECK(paket IN ('bulanan','tahunan')),
    rupiah INTEGER NOT NULL,
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {w}),
    kedaluwarsa TEXT NOT NULL CHECK(kedaluwarsa GLOB {w} AND kedaluwarsa>dibuat),
    CHECK((paket='bulanan' AND rupiah=39000) OR (paket='tahunan' AND rupiah=299000))
);
""".format(w=sk._WAKTU)


def _isian(**ubah):
    dasar = {k: pl.ke_teks(d[1]) for k, d in pl.DEFINISI.items()}
    return {**dasar, **ubah}


@pytest.fixture()
def db(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


def _atur(jalur, **ubah):
    with database.buka(jalur) as kon:
        pl.simpan(kon, _isian(**ubah), "akun_admin", KINI)


def _anak(kon, nama="Anak Uji"):
    siswa = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'guru')", (nama,)).lastrowid
    kon.commit()
    return siswa


def _lunasi(kon, siswa, waktu, paket="bulanan"):
    tagihan = store.buat_tagihan(kon, siswa, paket, waktu)
    unik = abs(hash((siswa, waktu))) % 10**6
    bukti = store.catat_bukti(kon, siswa, "image/png", 100, "%064x" % unik, "%032x" % unik, waktu)
    putusan.setujui(kon, tagihan["order_id"], ADMIN, waktu, bukti_dilihat=bukti["bukti_id"])
    return tagihan


def _snapshot(jalur):
    with sqlite3.connect(jalur) as kon:
        return {t: kon.execute("SELECT * FROM %s ORDER BY 1" % t).fetchall() for t in TABEL_HARIAN}


def _skema_order(jalur):
    with sqlite3.connect(jalur) as kon:
        return kon.execute("SELECT sql FROM sqlite_master WHERE name='harian_order'").fetchone()[0]


def _turunkan_ke_skema_lama(jalur):
    """Ubah `harian_order` kembali ke CHECK lama (seperti DB produksi sebelum rilis ini), lengkap dengan trigger."""
    kon = sqlite3.connect(jalur, isolation_level=None)
    kon.execute("PRAGMA foreign_keys = OFF")
    kon.execute("BEGIN")
    for (nama,) in kon.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name GLOB 'harian_*'").fetchall():
        kon.execute('DROP TRIGGER "%s"' % nama)
    kon.execute(DDL_ORDER_LAMA)
    kon.execute("INSERT INTO harian_order_lama SELECT id, siswa_id, paket, rupiah, dibuat, kedaluwarsa FROM harian_order")
    kon.execute("DROP TABLE harian_order")
    kon.execute("ALTER TABLE harian_order_lama RENAME TO harian_order")
    kon.execute("COMMIT")
    kon.executescript(sk.SKEMA_HARIAN_LANGGANAN)
    kon.close()
    assert "rupiah=39000" in _skema_order(jalur)


def _db_lama_berisi(tmp_path):
    """DB dengan skema lama dan satu siklus lunas, satu tagihan menunggu, satu tagihan terbuka (semua harga bawaan)."""
    jalur = tmp_path / "lama.db"
    database.siapkan(jalur)
    _turunkan_ke_skema_lama(jalur)
    with database.buka(jalur) as kon:
        a, b, c = _anak(kon, "Anak A"), _anak(kon, "Anak B"), _anak(kon, "Anak C")
        _lunasi(kon, a, T0, "tahunan")
        tb = store.buat_tagihan(kon, b, "bulanan", T0)
        store.catat_bukti(kon, b, "image/png", 100, "%064x" % 7, "%032x" % 7, T0)
        store.buat_tagihan(kon, c, "tahunan", T0)
        assert tb["nominal_transfer"] > 39000
    return jalur


# --- migrasi skema ---------------------------------------------------------------------------------

def test_skema_baru_memakai_rentang_harga_bukan_pasangan_tetap(tmp_path):
    jalur = tmp_path / "baru.db"
    database.siapkan(jalur)
    sql = _skema_order(jalur)
    assert "rupiah BETWEEN" in sql and "rupiah=39000" not in sql and "rupiah=299000" not in sql


def test_db_lama_menolak_harga_lain_sebelum_migrasi(tmp_path):
    jalur = _db_lama_berisi(tmp_path)
    with sqlite3.connect(jalur) as kon:
        kon.execute("PRAGMA foreign_keys = ON")
        anak = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES ('Anak D','P3','guru')").lastrowid
        with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
            kon.execute("INSERT INTO harian_order(id,siswa_id,paket,rupiah,dibuat,kedaluwarsa) VALUES (?,?,?,?,?,?)",
                        ("hor_" + "d" * 32, anak, "bulanan", 45000, T0, "2026-11-26T03:00:00"))


def test_migrasi_db_lama_menyalin_semua_baris_dan_melonggarkan_check(tmp_path):
    jalur = _db_lama_berisi(tmp_path)
    sebelum = _snapshot(jalur)
    assert all(len(sebelum[t]) for t in ("harian_order", "harian_tagihan", "harian_bukti", "harian_verifikasi", "harian_akses"))

    database.siapkan(jalur)

    assert _snapshot(jalur) == sebelum                       # tak satu baris pun berubah
    assert "rupiah BETWEEN" in _skema_order(jalur)
    with database.buka(jalur) as kon:
        assert kon.execute("PRAGMA foreign_key_check").fetchall() == []
        assert kon.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        baru = _anak(kon, "Anak Baru")
        kon.execute("INSERT INTO harian_order(id,siswa_id,paket,rupiah,dibuat,kedaluwarsa) VALUES (?,?,?,?,?,?)",
                    ("hor_" + "e" * 32, baru, "bulanan", 45000, T0, "2026-11-26T03:00:00"))
        for salah in (45500, 9000, 9_001_000, 0):            # bukan kelipatan, di bawah, di atas, nol
            with pytest.raises(sqlite3.IntegrityError):
                kon.execute("INSERT INTO harian_order(id,siswa_id,paket,rupiah,dibuat,kedaluwarsa) VALUES (?,?,?,?,?,?)",
                            ("hor_" + "f" * 32, _anak(kon, "x%d" % salah), "tahunan", salah, T0, "2026-11-26T03:00:00"))


def test_migrasi_memulihkan_trigger_ledger_dan_indeks(tmp_path):
    jalur = _db_lama_berisi(tmp_path)
    database.siapkan(jalur)
    with sqlite3.connect(jalur) as kon:
        trigger = {r[0] for r in kon.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='harian_order'")}
        indeks = {r[0] for r in kon.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='harian_order'")}
        assert {"harian_order_tolak_update", "harian_order_tolak_delete", "harian_order_tolak_replace",
                "harian_order_satu_terbuka"} <= trigger
        assert "idx_harian_order_siswa" in indeks
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            kon.execute("UPDATE harian_order SET rupiah = 1000")
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            kon.execute("DELETE FROM harian_order")
        # trigger lintas tabel yang memuat harian_order tetap hidup: nominal tagihan harus = rupiah order + kode unik
        order = kon.execute("SELECT id FROM harian_order LIMIT 1").fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError, match="tidak cocok"):
            kon.execute("INSERT INTO harian_tagihan(order_id,kode_unik,nominal_transfer,dibuat) VALUES (?,?,?,?)",
                        (order + "x"[:0], 1, 1, T0))


def test_migrasi_idempoten_dan_pemanggilan_kedua_tidak_membangun_ulang(tmp_path):
    jalur = _db_lama_berisi(tmp_path)
    database.siapkan(jalur)
    sesudah_pertama = _snapshot(jalur)
    database.siapkan(jalur)
    assert _snapshot(jalur) == sesudah_pertama
    kon = sqlite3.connect(jalur, isolation_level=None)
    kon.execute("PRAGMA foreign_keys = OFF")
    kon.execute("BEGIN")
    assert sk.perlebar_harga_order(kon) is False
    kon.execute("ROLLBACK")
    kon.close()


def test_perlebar_menolak_tanpa_transaksi_atau_dengan_fk_aktif_tanpa_mengubah_apa_pun(tmp_path):
    jalur = _db_lama_berisi(tmp_path)
    sebelum = _snapshot(jalur)
    kon = sqlite3.connect(jalur, isolation_level=None)
    with pytest.raises(sqlite3.IntegrityError, match="FK nonaktif"):
        sk.perlebar_harga_order(kon)                          # tanpa transaksi
    kon.execute("PRAGMA foreign_keys = ON")
    kon.execute("BEGIN")
    with pytest.raises(sqlite3.IntegrityError, match="FK nonaktif"):
        sk.perlebar_harga_order(kon)                          # transaksi ada tetapi FK hidup
    kon.execute("ROLLBACK")
    kon.close()
    assert _snapshot(jalur) == sebelum and "rupiah=39000" in _skema_order(jalur)


def test_migrasi_gagal_menggulung_balik_seluruhnya(tmp_path, monkeypatch):
    jalur = _db_lama_berisi(tmp_path)
    sebelum = _snapshot(jalur)
    monkeypatch.setattr(sk, "_KOLOM_ORDER", "id")             # salinan kolom tak lengkap -> NOT NULL gagal
    with pytest.raises(sqlite3.IntegrityError):
        database.siapkan(jalur)
    monkeypatch.undo()
    assert _snapshot(jalur) == sebelum and "rupiah=39000" in _skema_order(jalur)
    with sqlite3.connect(jalur) as kon:
        assert {r[0] for r in kon.execute("SELECT name FROM sqlite_master WHERE type='table' AND name GLOB 'harian_order*'")} \
            == {"harian_order"}
    database.siapkan(jalur)                                   # setelah gagal, percobaan berikutnya berhasil
    assert "rupiah BETWEEN" in _skema_order(jalur) and _snapshot(jalur) == sebelum


# --- pengaturan harga ----------------------------------------------------------------------------

def test_bawaan_harga_sama_dengan_katalog_awal(db):
    aktif = h.paket_berlaku()
    assert {k: p.rupiah for k, p in aktif.items()} == {"bulanan": 39_000, "tahunan": 299_000}
    assert {k: p.rupiah for k, p in h.PAKET.items()} == dict(harga_aturan.RUPIAH_HARIAN_AWAL)
    assert aktif["tahunan"].bulan == 12 and aktif["bulanan"].nama == "Bulanan"


@pytest.mark.parametrize("nilai", ["45000", " 45000 ", "10000", "9000000", "299000"])
def test_isian_harga_sah(nilai):
    assert pl.ubah_nilai("harga_harian_bulanan", nilai) == int(nilai)


@pytest.mark.parametrize("nilai", ["45500", "9000", "9001000", "0", "-39000", "39000.0", "3,9000", "abc", "", "٤٥٠٠٠",
                                   "45000 000", "0045000000", "+45000"])
def test_isian_harga_tak_sah_ditolak(nilai):
    with pytest.raises(pl.PengaturanTidakSah):
        pl.ubah_nilai("harga_harian_bulanan", nilai)


def test_harga_tersimpan_rusak_kembali_ke_bawaan(db):
    with database.buka(db) as kon:
        kon.execute(pl.DDL)
        kon.execute("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES ('harga_harian_bulanan', '45500', ?, 'x')", (KINI,))
    assert h.paket_berlaku()["bulanan"].rupiah == 39_000


def test_harga_baru_berlaku_dan_tercatat_sebagai_riwayat_append_only(db):
    _atur(db, harga_harian_bulanan="45000", harga_harian_tahunan="360000")
    assert {k: p.rupiah for k, p in h.paket_berlaku().items()} == {"bulanan": 45_000, "tahunan": 360_000}
    _atur(db, harga_harian_bulanan="46000", harga_harian_tahunan="360000")
    with sqlite3.connect(db) as kon:
        riwayat = kon.execute("SELECT kunci, nilai FROM pengaturan_les WHERE kunci GLOB 'harga_harian_*' ORDER BY id").fetchall()
    assert riwayat == [("harga_harian_bulanan", "45000"), ("harga_harian_tahunan", "360000"), ("harga_harian_bulanan", "46000")]


# --- snapshot harga di order -------------------------------------------------------------------------

def test_tagihan_baru_memakai_harga_aktif_dan_menguncinya_di_order(db):
    _atur(db, harga_harian_bulanan="45000")
    with database.buka(db) as kon:
        t = store.buat_tagihan(kon, _anak(kon), "bulanan", T0, acak=lambda bebas: bebas[6])
        assert (t["kode_unik"], t["nominal_transfer"]) == (7, 45_007)
        assert kon.execute("SELECT rupiah FROM harian_order WHERE id=?", (t["order_id"],)).fetchone()[0] == 45_000


def test_perubahan_harga_tidak_menyentuh_order_yang_sudah_terbit(db):
    with database.buka(db) as kon:
        anak = _anak(kon)
        lama = store.buat_tagihan(kon, anak, "bulanan", T0)
        assert lama["nominal_transfer"] - lama["kode_unik"] == 39_000
    _atur(db, harga_harian_bulanan="50000")
    with database.buka(db) as kon:
        ada = store.tampilan_terbuka(kon, anak, T0)
        assert ada.paket.rupiah == 39_000 and ada.nominal == 39_000 + lama["kode_unik"]      # tampilan = angka tersimpan
        ulang = store.buat_tagihan(kon, anak, "bulanan", T0)                                # idempoten: order lama dikembalikan
        assert (ulang["baru"], ulang["order_id"], ulang["nominal_transfer"]) == (False, lama["order_id"], lama["nominal_transfer"])
        bukti = store.catat_bukti(kon, anak, "image/png", 100, "%064x" % 1, "%032x" % 1, T0)
        putusan.setujui(kon, lama["order_id"], ADMIN, T0, bukti_dilihat=bukti["bukti_id"])   # lunas pada harga lama
        assert kon.execute("SELECT rupiah FROM harian_order WHERE id=?", (lama["order_id"],)).fetchone()[0] == 39_000
        baru = store.buat_tagihan(kon, anak, "bulanan", "2026-12-30T03:00:00")
        assert baru["nominal_transfer"] - baru["kode_unik"] == 50_000                        # siklus berikutnya: harga baru


def test_harga_tahunan_dan_bulanan_terpisah(db):
    _atur(db, harga_harian_tahunan="320000")
    with database.buka(db) as kon:
        a = store.buat_tagihan(kon, _anak(kon, "A"), "tahunan", T0)
        b = store.buat_tagihan(kon, _anak(kon, "B"), "bulanan", T0)
    assert a["nominal_transfer"] - a["kode_unik"] == 320_000 and b["nominal_transfer"] - b["kode_unik"] == 39_000


def test_paket_asing_tetap_ditolak_dengan_harga_diatur(db):
    _atur(db, harga_harian_bulanan="45000")
    with database.buka(db) as kon:
        for salah in ("gratis", "", None, 45000, "BULANAN"):
            with pytest.raises(Exception):
                store.buat_tagihan(kon, _anak(kon, "z%s" % salah), salah, T0)
        assert kon.execute("SELECT COUNT(*) FROM harian_order").fetchone()[0] == 0


# --- validasi lintas produk ----------------------------------------------------------------------------

def test_harga_awal_harian_lolos_validasi_harian():
    assert hv.validasi_harga_harian({"bulanan": 39_000, "tahunan": 299_000}, LAIN) is None


@pytest.mark.parametrize("harian,pola", [
    ({"bulanan": 39_000, "tahunan": 251_000}, "beririsan"),     # sama dengan Mini 8 pertemuan setelah potongan Peta
    ({"bulanan": 39_000, "tahunan": 300_000}, "beririsan"),     # sama dengan Mini
    ({"bulanan": 49_000, "tahunan": 299_000}, "beririsan"),     # sama dengan Peta
    ({"bulanan": 39_500, "tahunan": 299_000}, "kelipatan"),
    ({"bulanan": 9_000, "tahunan": 299_000}, "rentang"),
    ({"bulanan": 39_000.0, "tahunan": 299_000}, "bilangan bulat"),
    ({"bulanan": True, "tahunan": 299_000}, "bilangan bulat"),
    ({"bulanan": 39_000}, "tepat paket"),
    ({"bulanan": 39_000, "tahunan": 299_000, "mingguan": 10_000}, "tepat paket"),
])
def test_validasi_harga_harian_menolak(harian, pola):
    with pytest.raises(ValueError, match=pola):
        hv.validasi_harga_harian(harian, LAIN)


def test_harga_harian_tertinggi_masih_di_bawah_batas_bersama_kode_unik():
    assert harga_aturan.HARGA_MAKS + harga_aturan.KODE_MAKS <= harga_aturan.BATAS_RUPIAH
    assert hv.validasi_harga_harian({"bulanan": 800_000, "tahunan": harga_aturan.HARGA_MAKS}, LAIN) is None


def test_harga_kelas_diperiksa_terhadap_harga_harian_yang_berlaku(db):
    assert hv.validasi_harga("private", 640_000, {"mini": 300_000, "peta": 49_000}) is None
    _atur(db, harga_harian_tahunan="251000")                  # kini sama dengan Mini 8 pertemuan setelah potongan
    with pytest.raises(ValueError, match="beririsan"):
        hv.validasi_harga("private", 640_000, {"mini": 300_000, "peta": 49_000})


# --- tampilan ----------------------------------------------------------------------------------------

def test_halaman_dan_kartu_memakai_harga_aktif(db):
    assert harian_pages.teks_harga_ortu() == "Rp39.000/bulan"
    _atur(db, harga_harian_bulanan="45000")
    assert harian_pages.teks_harga_ortu() == "Rp45.000/bulan"


def test_halaman_harga_admin_menampilkan_harga_harian_aktif(db):
    _atur(db, harga_harian_bulanan="45000", harga_harian_tahunan="360000")
    baris = {b.kode: b.rupiah for b in admin_harga_baca._baris_harian()}
    assert baris == {"bulanan": 45_000, "tahunan": 360_000}


# --- HTTP admin ----------------------------------------------------------------------------------------

@pytest.fixture()
def siap(kidup):  # noqa: F811
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    return kidup


def _token(cookie, target="pengaturan", revisi=None):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    isi = {"target_id": target, "target_revisi": pl.revisi() if revisi is None else revisi}
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, "pengaturan_les_simpan", isi),
            "reauth": SANDI_ADMIN}


def _jumlah():
    with database.buka() as kon:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE name='pengaturan_les'").fetchone()
        return kon.execute("SELECT COUNT(*) FROM pengaturan_les").fetchone()[0] if ada else 0


def test_halaman_pengaturan_memuat_harga_harian_sebagai_nilai_tersembunyi_dan_tautan(siap):
    # F9: isian harga harian pindah ke /admin/harga; di Pengaturan les tinggal field tersembunyi (supaya isian
    # lain tetap bisa disimpan) dan tautan ke halaman Harga & rekening.
    cookie = login_admin(siap)
    kode, isi, _ = minta_admin(siap, RUTE, cookie)
    assert kode == 200
    for kunci in pl.KUNCI_HARGA_HARIAN.values():
        assert '<input type="hidden" name="%s" value="' % kunci in isi
        assert 'type="number" name="%s"' % kunci not in isi
    assert 'name="harga_harian_bulanan" min=' not in isi
    assert 'href="/admin/harga"' in isi and ">Harga &amp; rekening</a>" in isi  # tombol kecil catatan kaki ikut mockup (d1f911e8)


def test_admin_mengubah_harga_harian_dan_berlaku_tanpa_rilis(siap):
    cookie = login_admin(siap)
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(harga_harian_bulanan="45000")})
    assert kode == 303 and _jumlah() == 1
    assert pl.semua()["harga_harian_bulanan"] == 45_000 and h.paket_berlaku()["bulanan"].rupiah == 45_000


def test_simpan_dari_aturan_les_tetap_kembali_ke_aturan_les(siap):
    cookie = login_admin(siap)
    kode, _isi, tajuk = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(harga_harian_bulanan="45000")})
    assert (kode, tajuk["Location"]) == (303, RUTE)


@pytest.mark.parametrize("ubah", [
    {"harga_harian_tahunan": "251000"},                       # beririsan dengan nominal Mini
    {"harga_harian_bulanan": "300000"},                       # sama dengan Mini
    {"harga_harian_bulanan": "49000"},                        # sama dengan Peta
    {"harga_harian_bulanan": "45500"},                        # bukan kelipatan
    {"harga_harian_bulanan": "9000"},                         # di bawah rentang
    {"harga_harian_bulanan": "abc"},
])
def test_harga_harian_buruk_ditolak_tanpa_tulis(siap, ubah):
    cookie = login_admin(siap)
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(**ubah)})
    assert kode == 400 and _jumlah() == 0
    assert h.paket_berlaku()["bulanan"].rupiah == 39_000 and h.paket_berlaku()["tahunan"].rupiah == 299_000


def test_pengaturan_lain_tetap_bisa_disimpan_walau_harga_tidak_berubah(siap):
    cookie = login_admin(siap)
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(wa_antrean_aktif="0")})
    assert kode == 303 and _jumlah() == 1


def test_bukan_admin_tidak_bisa_mengubah_harga_harian(siap):
    acuan = minta_mentah(siap, "/admin/tidak-ada-sama-sekali", siap.a.akun)
    kode, isi, _ = minta_mentah(siap, RUTE, siap.a.akun)
    assert (kode, isi) == (acuan[0], acuan[1]) and _jumlah() == 0


# --- perbaikan temuan security-review 30 Nov 2026 -----------------------------------------------------------

def test_form_usang_tidak_menimpa_penyimpanan_lain(siap):
    """Admin A membuka form; admin B menyimpan harga baru; simpan A (form lama) harus ditolak 409 tanpa menimpa."""
    cookie = login_admin(siap)
    usang = _token(cookie)                                              # form A dibuka pada revisi 0
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(harga_harian_bulanan="55000")})
    assert kode == 303 and pl.semua()["harga_harian_bulanan"] == 55_000
    sebelum = _jumlah()
    kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**usang, **_isian(wa_antrean_aktif="0")})   # A mengubah hal lain
    assert kode == 409
    assert pl.semua()["harga_harian_bulanan"] == 55_000 and pl.semua()["wa_antrean_aktif"] is True and _jumlah() == sebelum


def test_form_dengan_revisi_terkini_tetap_bisa_disimpan_berturut_turut(siap):
    cookie = login_admin(siap)
    for harga in ("45000", "46000", "47000"):
        kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**_token(cookie), **_isian(harga_harian_bulanan=harga)})
        assert kode == 303
    assert pl.semua()["harga_harian_bulanan"] == 47_000


def test_tinjauan_tanpa_revisi_atau_revisi_bukan_bilangan_ditolak_tanpa_tulis(siap):
    cookie = login_admin(siap)
    akun = auth.cari_akun(AKUN_ADMIN[0])
    for isi in ({"target_id": "pengaturan"}, {"target_id": "pengaturan", "target_revisi": "0"}):
        token = {"csrf": admin_http._csrf(akun, cookie),
                 "tinjauan": admin_security.buat_tinjauan(akun, cookie, "pengaturan_les_simpan", isi),
            "reauth": SANDI_ADMIN}
        kode, _isi, _ = minta_admin(siap, RUTE, cookie, {**token, **_isian(harga_harian_bulanan="45000")})
        assert kode in (400, 403), isi
    assert _jumlah() == 0 and h.paket_berlaku()["bulanan"].rupiah == 39_000


def test_revisi_pengaturan_naik_tiap_penyimpanan_dan_nol_bila_belum_ada(db):
    assert pl.revisi() == 0
    _atur(db, harga_harian_bulanan="45000")
    satu = pl.revisi()
    assert satu >= 1
    _atur(db, harga_harian_bulanan="45000")           # tanpa perubahan: tidak menulis, revisi tetap
    assert pl.revisi() == satu
    _atur(db, harga_harian_bulanan="46000")
    assert pl.revisi() > satu


@pytest.mark.parametrize("harian", [
    {"bulanan": 9_000_000, "tahunan": 299_000},      # salah ketik: bulanan jauh di atas tahunan
    {"bulanan": 39_000, "tahunan": 39_000},          # sama
    {"bulanan": 39_000, "tahunan": 30_000},          # tahunan lebih murah dari satu bulan
    {"bulanan": 39_000, "tahunan": 470_000},         # lebih dari 12 bulan harga bulanan (468.000)
])
def test_hubungan_harga_bulanan_tahunan_masuk_akal(harian):
    with pytest.raises(ValueError, match="tahunan harus lebih besar"):
        hv.validasi_harga_harian(harian, LAIN)


def test_tahunan_tepat_dua_belas_bulan_masih_sah():
    assert hv.validasi_harga_harian({"bulanan": 39_000, "tahunan": 468_000}, LAIN) is None
