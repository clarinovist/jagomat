"""Kartu les halaman orang tua (C2): pembaca baca-saja dari DB admin sintetis, dan render kartu tanpa form.

Data sintetis: order dan penempatan lewat `kelas_kit` dan `jadwal_store`, `kini` disuntik langsung.
Tidak ada jaringan dan tidak ada data anak nyata.
"""
from __future__ import annotations

import contextlib
import hashlib
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import admin_store
import database
import guru_catatan_dasar
import jadwal_store as js
import kelas_alur_baca
import kelas_kit
import orang_tua_data as data_modul
import orang_tua_http
import orang_tua_kartu_les as kartu
import orang_tua_kartu_les_baca as baca_modul
import orang_tua_pages as halaman
import paket_guru_baca
import schema_jadwal
import schema_tagihan_catatan
from pesanan_kit import AKUN_A, AKUN_B

AWALAN_TULIS = ("INSERT", "UPDATE", "DELETE", "REPLACE", "CREATE", "ALTER", "DROP", "BEGIN IMMEDIATE")
ADMIN = "admin_sintetis"
GURU = "akun_" + "9" * 32
FORMAT = "%Y-%m-%dT%H:%M:%S"
KINI = kelas_kit.KINI
SEKARANG = kelas_kit.SESUDAH_UPLOAD
TANGGAL_MINI = "2026-11-21"
NAMA_KELOMPOK = "Kelompok Bilangan"
NAMA_ANAK_LAIN = "Anak Lain Sintetis"
NAMA_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")


@pytest.fixture()
def db(tmp_path):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    schema_tagihan_catatan.migrasikan(path)
    return path


@pytest.fixture()
def kon(db):
    with js.buka(db, tulis_data=True) as koneksi:
        yield koneksi


def _tambah_menit(waktu: str, menit: int) -> str:
    return (datetime.strptime(waktu, FORMAT) + timedelta(minutes=menit)).strftime(FORMAT)


def _pertemuan(kon, *, kelompok_id=None, order_id=None):
    kolom, nilai = ("kelompok_id", kelompok_id) if kelompok_id is not None else ("order_id", order_id)
    return [dict(b) for b in kon.execute(
        "SELECT id,ke,mulai,menit,dibatalkan FROM jadwal_pertemuan WHERE %s=? ORDER BY mulai,id" % kolom, (nilai,))]


def _kelompok(kon, nama=NAMA_KELOMPOK):
    return js.buat_kelompok(kon, ADMIN, nama=nama, lokasi="Ruang 1", guru_id=GURU, kuota=5,
                            tanggal=TANGGAL_MINI, jam="09:00", sekarang=KINI)


def _mini(kon, siswa=1, akun=AKUN_A):
    order = kelas_kit.lunas(kon, siswa, "mini", akun=akun)
    kid = _kelompok(kon)
    js.tempatkan(kon, ADMIN, order.order_id, kelompok_id=kid, sekarang=SEKARANG)
    return order.order_id, kid


def _privat(kon, siswa=1, akun=AKUN_A):
    order = kelas_kit.lunas(kon, siswa, "private", akun=akun)
    js.tempatkan(kon, ADMIN, order.order_id, guru_id=GURU, tanggal="2026-11-23", jam="16:30", sekarang=SEKARANG)
    return order.order_id


def _hash_berkas(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _les_mini(**ganti):
    dasar = dict(paket_kode="mini", paket_nama="Mini Class", mode="online", sesi_selesai=3, total=8,
                 jadwal_rutin="Selasa & Kamis, 16.00", kelompok=NAMA_KELOMPOK,
                 berikutnya={"ke": 4, "mulai": "2026-12-10T09:00:00", "menit": 60, "berlangsung": False})
    return baca_modul.Les(**{**dasar, **ganti})


def _les_privat(**ganti):
    return _les_mini(paket_kode="private", paket_nama="Private", kelompok=None, **ganti)


# --- pembaca (DB sintetis) ---------------------------------------------------------------------------

def test_tanpa_penempatan_tidak_ada_les(kon):
    kelas_kit.lunas(kon, 1, "private", akun=AKUN_A)
    assert baca_modul.baca_les(kon, AKUN_A, 1, KINI) is None


def test_sesi_berikutnya_melewati_pertemuan_dibatalkan(kon):
    oid = _privat(kon)
    pertama = _pertemuan(kon, order_id=oid)[0]
    kon.execute("UPDATE jadwal_pertemuan SET dibatalkan=1 WHERE id=?", (pertama["id"],))
    les = baca_modul.baca_les(kon, AKUN_A, 1, KINI)
    assert les.berikutnya["ke"] == 2


def test_sesi_selesai_tidak_menghitung_pertemuan_dibatalkan(kon):
    oid = _privat(kon)
    rows = _pertemuan(kon, order_id=oid)
    kon.execute("UPDATE jadwal_pertemuan SET dibatalkan=1 WHERE id=?", (rows[0]["id"],))
    kini = _tambah_menit(rows[2]["mulai"], 0)  # sesi 1 dibatalkan, sesi 2 sudah lewat, sesi 3 baru mulai
    assert baca_modul.baca_les(kon, AKUN_A, 1, kini).sesi_selesai == 1


def test_tujuh_dari_delapan_belum_selesai_dan_delapan_dari_delapan_selesai(kon):
    oid = _privat(kon)
    rows = _pertemuan(kon, order_id=oid)
    assert len(rows) == 8
    tujuh = baca_modul.baca_les(kon, AKUN_A, 1, _tambah_menit(rows[6]["mulai"], rows[6]["menit"]))
    delapan = baca_modul.baca_les(kon, AKUN_A, 1, _tambah_menit(rows[7]["mulai"], rows[7]["menit"]))
    assert (tujuh.sesi_selesai, tujuh.selesai) == (7, False)
    assert (delapan.sesi_selesai, delapan.selesai) == (8, True)


def test_jadwal_rutin_diambil_dari_hari_dan_jam_wib_pertemuan(kon):
    oid = _privat(kon)
    les = baca_modul.baca_les(kon, AKUN_A, 1, KINI)
    hari = {(datetime.strptime(r["mulai"], FORMAT) + timedelta(hours=7)).weekday()
            for r in _pertemuan(kon, order_id=oid)}
    harapan = " & ".join(NAMA_HARI[i] for i in sorted(hari)) + ", 16.30"
    assert les.jadwal_rutin == harapan


def test_mini_membawa_nama_kelompok_dan_jumlah_anggota(kon, monkeypatch):
    monkeypatch.setattr(kelas_alur_baca, "nama_guru", lambda guru_id: "Bu Guru" if guru_id else None)
    _mini(kon)
    les = baca_modul.baca_les(kon, AKUN_A, 1, KINI)
    assert les.paket_kode == "mini" and les.kelompok == NAMA_KELOMPOK
    assert les.guru == "Bu Guru" and les.anggota_kelompok == 1
    assert NAMA_ANAK_LAIN not in repr(les)


def test_akun_atau_anak_lain_tidak_membaca_les(kon):
    _privat(kon)
    assert baca_modul.baca_les(kon, AKUN_B, 1, KINI) is None
    assert baca_modul.baca_les(kon, AKUN_A, 2, KINI) is None


def test_nama_kelompok_kosong_atau_spasi_dianggap_tidak_sah():
    assert baca_modul.nama_kelompok_sah("   ") is None
    assert baca_modul.nama_kelompok_sah("") is None
    assert baca_modul.nama_kelompok_sah(" Kelompok A ") == "Kelompok A"


def test_baca_berkas_tidak_mengubah_db_admin(db, kon):
    _privat(kon)
    kon.commit()
    sebelum = _hash_berkas(db)
    baca_modul.baca(AKUN_A, 1, KINI, path=db)
    assert _hash_berkas(db) == sebelum


def test_galat_baca_menjadi_tanpa_les(tmp_path):
    assert baca_modul.baca(AKUN_A, 1, KINI, path=tmp_path / "tidak-ada.db") is None


def test_berkas_admin_belum_ada_tidak_dibuat_oleh_pembaca(tmp_path):
    berkas = tmp_path / "tidak-ada.db"
    baca_modul.baca(AKUN_A, 1, KINI, path=berkas)
    assert not berkas.exists()


def test_pembaca_les_hanya_mengirim_select(db, monkeypatch):
    with js.buka(db, tulis_data=True) as kon:
        _privat(kon)
    jejak = []
    buka_asli = js.buka

    @contextlib.contextmanager
    def buka_terlacak(path, **_):
        with buka_asli(path) as koneksi:
            koneksi.set_trace_callback(jejak.append)
            try:
                yield koneksi
            finally:
                koneksi.set_trace_callback(None)

    monkeypatch.setattr(baca_modul.jadwal_store, "buka", buka_terlacak)
    assert baca_modul.baca(AKUN_A, 1, KINI, path=db) is not None
    assert jejak and not [p for p in jejak if p.lstrip().upper().startswith(AWALAN_TULIS)]


def test_pembaca_catatan_tanpa_berkas_tidak_membuat_berkas(tmp_path, monkeypatch):
    berkas = tmp_path / "catatan-belum-ada.db"
    monkeypatch.setenv(guru_catatan_dasar.ENV_DB, str(berkas))
    assert baca_modul.baca_catatan(1) is None
    assert not berkas.exists()


def test_jalur_tautan_merender_kartu_les_tanpa_tulis_dan_tanpa_tombol_admin(tmp_path, monkeypatch, db):
    utama = tmp_path / "utama.db"
    database.siapkan(utama)
    with database.buka(utama) as kon_utama:
        siswa = database.tambah_siswa(kon_utama, "Raka Sintetis", pemilik="guru-uji")
    monkeypatch.setattr(admin_store, "BAWAAN", db)
    monkeypatch.setattr(orang_tua_http.paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(orang_tua_http.alur, "waktu_sekarang", lambda: KINI)  # sesi pertama masih akan datang
    monkeypatch.setenv(guru_catatan_dasar.ENV_DB, str(tmp_path / "catatan-belum-ada.db"))
    with js.buka(db, tulis_data=True) as kon_admin:
        oid = kelas_kit.lunas(kon_admin, siswa, "private", akun=AKUN_A).order_id
        js.tempatkan(kon_admin, ADMIN, oid, guru_id=GURU, tanggal="2026-11-23", jam="16:30", sekarang=SEKARANG)
    sebelum = _hash_berkas(db)
    with database.buka(utama) as kon_utama:
        ctx = orang_tua_http.konteks_tautan(AKUN_A, siswa)
        isi = orang_tua_http.isi_halaman(kon_utama, ctx, ada_pin=False, baca_saja=True).decode()
    assert _hash_berkas(db) == sebelum
    assert 'id="ortu-les-berikutnya"' in isi and 'id="ortu-paket-les"' in isi
    kartu_les = isi[isi.index('id="ortu-les-berikutnya"'):isi.index('id="ortu-hasil-cek"')]
    assert "<form" not in kartu_les and "<button" not in kartu_les and "<input" not in kartu_les
    assert "/murid/paket/ganti" not in isi and "Jeda atau berhenti" not in isi  # tombol ganti/jeda hanya di akun murid
    assert "Dibuka dari akun" not in isi  # penanda asal hanya di akun murid (HOT-1)


# --- render kartu (data sintetis langsung) -----------------------------------------------------------

def test_les_berikutnya_menampilkan_hari_jam_wib_online_dan_sesi_n_dari_8():
    html = kartu.kartu_les_berikutnya(_les_mini())
    assert "Kamis, 10 Des · 16.00" in html and "Online" in html and "Sesi 4 dari 8" in html


def test_les_berikutnya_menandai_sesi_yang_sedang_berlangsung():
    les = _les_mini(berikutnya={"ke": 4, "mulai": "2026-12-10T09:00:00", "menit": 60, "berlangsung": True})
    assert "Sedang berlangsung" in kartu.kartu_les_berikutnya(les)


def test_paket_menampilkan_lunas_progres_dan_jadwal_rutin():
    html = kartu.kartu_paket(_les_mini(), pilihan_lain=False, kelas=None)
    assert "Lunas" in html and "3 dari 8 sesi selesai" in html and "Selasa &amp; Kamis, 16.00" in html


def test_paket_mini_menampilkan_guru_sisa_sesi_dan_jumlah_anak():
    html = kartu.kartu_paket(_les_mini(guru="Bu Guru", anggota_kelompok=4), pilihan_lain=False, kelas=None)
    assert "Guru: Bu Guru" in html
    assert "3 dari 8 sesi selesai · Sisa 5 sesi" in html
    assert f"Kelompok {NAMA_KELOMPOK} · 4 anak" in html


def test_mini_menampilkan_kelompok_dan_private_tidak():
    assert f"Kelompok {NAMA_KELOMPOK}" in kartu.kartu_paket(_les_mini(), pilihan_lain=False, kelas=None)
    assert "Kelompok" not in kartu.kartu_paket(_les_privat(), pilihan_lain=False, kelas=None)


def test_kelompok_tidak_sah_tidak_dirender():
    assert "Kelompok" not in kartu.kartu_paket(_les_mini(kelompok=None), pilihan_lain=False, kelas=None)


def test_selesai_menampilkan_ucapan_dan_tautan_pilih_tanpa_angka_perubahan():
    html = kartu.kartu_selesai(_les_mini(sesi_selesai=8), "Anak Sintetis", pilihan_lain=False, kelas=None)
    assert "Lanjut ke paket berikutnya" in html and 'href="/murid/paket/pilih"' in html
    assert "8 sesi" in html
    for terlarang in ("Perubahan", "Mulai cek ulang", "Cek kemampuan ulang", "Les berikutnya"):
        assert terlarang not in html


def test_catatan_private_di_escape_dan_tanpa_nama_guru():
    catatan = {"ke": 3, "mulai": "2026-12-08T09:00:00", "materi": ["Nilai tempat"],
               "catatan": "<script>x</script> lancar & rapi", "catatan_kelompok": None, "nama_guru": None}
    html = kartu.kartu_catatan(catatan, nama_anak="Anak Sintetis")
    assert "&lt;script&gt;" in html and "<script>" not in html and "&amp; rapi" in html
    assert "Materi: Nilai tempat" in html and "Selasa, 8 Des" in html and "Guru" in html


def test_nama_guru_tidak_pernah_ditulis_sebagai_kak_nama():
    catatan = {"ke": 3, "mulai": "2026-12-08T09:00:00", "materi": ["Nilai tempat"],
               "catatan": "Sudah lancar.", "catatan_kelompok": None, "nama_guru": "Nama Guru Sintetis"}
    assert "Kak" not in kartu.kartu_catatan(catatan, nama_anak="Anak Sintetis")
    assert "Nama Guru Sintetis" not in kartu.kartu_catatan(catatan, nama_anak="Anak Sintetis")


def test_catatan_mini_menampilkan_materi_kelompok_dan_catatan_khusus():
    catatan = {"ke": 3, "mulai": "2026-12-08T09:00:00", "materi": ["Nilai tempat ribuan"],
               "catatan": "Perlu teliti.", "catatan_kelompok": "Nilai tempat ribuan, lalu 4 angka",
               "nama_guru": None}
    html = kartu.kartu_catatan(catatan, nama_anak="Anak Sintetis")
    assert "Materi kelompok: Nilai tempat ribuan, lalu 4 angka" in html and "Perlu teliti." in html


def test_blok_tanpa_data_kosong_dan_tanpa_form_button_input():
    assert kartu.blok(None, None, "Anak", pilihan_lain=True, kelas=None) == ""
    html = kartu.blok(_les_mini(), {"ke": 1, "mulai": "2026-12-01T09:00:00", "materi": ["a"], "catatan": "b",
                                   "catatan_kelompok": None, "nama_guru": None}, "Anak", pilihan_lain=True,
                                   kelas=None)
    assert html and "<form" not in html and "<button" not in html and "<input" not in html


def test_paket_guru_baca_mengembalikan_guru_kelompok_dan_jumlah_anggota(db, monkeypatch):
    monkeypatch.setattr(admin_store, "BAWAAN", db)
    monkeypatch.setattr(kelas_alur_baca, "nama_guru", lambda guru_id: "Bu Guru" if guru_id else None)
    with js.buka(db, tulis_data=True) as kon:
        oid_mini, _kid = _mini(kon)
    assert paket_guru_baca.ringkas_order(oid_mini) == {
        "guru": "Bu Guru", "kelompok": NAMA_KELOMPOK, "anggota": 1}
    assert paket_guru_baca.ringkas_order("kor_" + "0" * 32) == {"guru": None, "kelompok": None, "anggota": 0}


def test_paket_guru_baca_private_tanpa_kelompok(db, monkeypatch):
    monkeypatch.setattr(admin_store, "BAWAAN", db)
    monkeypatch.setattr(kelas_alur_baca, "nama_guru", lambda guru_id: "Bu Guru" if guru_id else None)
    with js.buka(db, tulis_data=True) as kon:
        oid = _privat(kon)
    assert paket_guru_baca.ringkas_order(oid) == {"guru": "Bu Guru", "kelompok": None, "anggota": 0}


def test_tautan_minta_ganti_guru_wa_memakai_kode_murid_tanpa_nama():
    nomor = "https://wa.me/6281234567890"
    href = kartu.href_wa_ganti_guru(nomor, "JM-K7P-4QX", kelas=None, paket_nama="")
    assert href.startswith(nomor + "?text=") and "JM-K7P-4QX" in href
    html = kartu.kartu_paket(_les_mini(), pilihan_lain=False, kelas=None, wa_ganti_guru=href)
    assert "Minta ganti guru" in html and 'rel="noopener noreferrer"' in html
    assert "Raka" not in href and "Sintetis" not in href


def test_tautan_minta_ganti_guru_hilang_tanpa_nomor_atau_kode():
    assert kartu.href_wa_ganti_guru("", "JM-K7P-4QX", kelas=None, paket_nama="") == ""
    assert kartu.href_wa_ganti_guru("https://wa.me/6281234567890", None, kelas=None, paket_nama="") == ""
    assert "Minta ganti guru" not in kartu.kartu_paket(_les_mini(), pilihan_lain=False, kelas=None)
    html = kartu.blok(_les_mini(), None, "Anak", pilihan_lain=True, kelas=None, nomor_wa="https://wa.me/6281234567890",
                      kode_murid="JM-K7P-4QX")
    assert "Minta ganti guru" in html


def test_pilihan_lain_jalur_tautan_hanya_wa_admin_tanpa_rute_tulis():
    nomor = "https://wa.me/6281234567890"
    html = kartu.blok(_les_mini(), None, "Anak", pilihan_lain=True, kelas=None, nomor_wa=nomor,
                      kode_murid="JM-K7P-4QX", baca_saja=True)
    assert "Pilihan lain" in html and "Hubungi admin lewat WhatsApp" in html and "wa.me" in html
    assert "/murid/paket/ganti" not in html and "Ganti ke Mini Class" not in html and "Jeda atau berhenti" not in html


def test_pilihan_lain_akun_murid_tetap_menampilkan_rute_tulis():
    html = kartu.blok(_les_privat(), None, "Anak", pilihan_lain=True, kelas=None,
                      nomor_wa="https://wa.me/6281234567890", kode_murid="JM-K7P-4QX", baca_saja=False)
    assert "/murid/paket/ganti" not in html and "Ganti ke Mini Class" in html and "Jeda atau berhenti" in html
    assert "Hubungi admin lewat WhatsApp" not in html
    wa = [b for b in html.split("<a ") if "Ganti ke Mini Class" in b or "Jeda atau berhenti" in b]
    assert len(wa) == 2 and all('href="https://wa.me/6281234567890?text=' in b for b in wa)
    assert all("JM-K7P-4QX" in urllib.parse.unquote(b) for b in wa)


def test_paket_selesai_jalur_tautan_mengganti_tombol_cek_ulang_dengan_teks():
    selesai = {"hadir": 8, "total": 8, "materi": [], "catatan_guru": None, "cek_ulang": None}
    html = kartu.kartu_selesai(_les_mini(sesi_selesai=8), "Anak", pilihan_lain=True, kelas=None, selesai=selesai,
                               wa_pindah="https://wa.me/6281234567890", baca_saja=True)
    assert "Minta anak membuka akunnya untuk cek ulang." in html
    assert "Mulai cek ulang" not in html and "/murid/paket/ganti" not in html
    assert "Hubungi admin lewat WhatsApp" in html


def test_paket_selesai_akun_murid_tetap_menampilkan_tombol_cek_ulang():
    selesai = {"hadir": 8, "total": 8, "materi": [], "catatan_guru": None, "cek_ulang": "/murid/cek-ulang"}
    html = kartu.kartu_selesai(_les_mini(sesi_selesai=8), "Anak", pilihan_lain=True, kelas=None, selesai=selesai)
    assert "Mulai cek ulang" in html and 'href="/murid/cek-ulang"' in html


def test_pilihan_lain_hanya_untuk_akun_dan_mini_tanpa_ganti_ke_mini():
    tanpa_akun = kartu.blok(_les_privat(), None, "Anak", pilihan_lain=False, kelas=None)
    assert "/murid/paket/ganti" not in tanpa_akun
    nomor = "https://wa.me/6281234567890"
    privat = kartu.blok(_les_privat(), None, "Anak", pilihan_lain=True, kelas=None, nomor_wa=nomor, kode_murid="JM-K7P-4QX")
    assert "Ganti ke Mini Class" in privat and "Jeda atau berhenti" in privat
    mini = kartu.blok(_les_mini(), None, "Anak", pilihan_lain=True, kelas=None, nomor_wa=nomor, kode_murid="JM-K7P-4QX")
    assert "Ganti ke Mini Class" not in mini and "Jeda atau berhenti" in mini


def test_tautan_ganti_paket_hilang_tanpa_nomor_atau_kode_dan_tanpa_nama_anak():
    nomor = "https://wa.me/6281234567890"
    assert kartu.href_wa_ganti_paket("", "JM-K7P-4QX", kartu.PESAN_JEDA, kelas=None, paket_nama="") == ""
    assert kartu.href_wa_ganti_paket(nomor, None, kartu.PESAN_JEDA, kelas=None, paket_nama="") == ""
    kosong = kartu.blok(_les_privat(), None, "Anak", pilihan_lain=True, kelas=None)
    assert "Pilihan lain" not in kosong and "Jeda atau berhenti" not in kosong
    html = kartu.blok(_les_privat(), None, "Rahasia Nama", pilihan_lain=True, kelas=None, nomor_wa=nomor, kode_murid="JM-K7P-4QX")
    tautan = [b for b in html.split("<a ") if "Jeda atau berhenti" in b][0]
    assert "Rahasia" not in urllib.parse.unquote(tautan) and "JM-K7P-4QX" in urllib.parse.unquote(tautan)


# --- komposisi di halaman ----------------------------------------------------------------------------

def _data() -> data_modul.DataOrangTua:
    return data_modul.DataOrangTua("Anak Sintetis", {"status": "belum_mulai"}, None, None)


def test_kartu_les_tidak_tampil_tanpa_gate_paket():
    html = halaman.halaman_isi(_data(), False, tautan_paket=False, les=_les_mini()).decode()
    assert 'id="ortu-les-berikutnya"' not in html and "Les berikutnya" not in html


def test_kartu_les_berada_setelah_hero_dan_sebelum_cek():
    html = halaman.halaman_isi(_data(), False, tautan_paket=True, les=_les_mini(), catatan=None).decode()
    penanda = ('class="ortu-judul-hero-st"', 'id="ortu-les-berikutnya"', 'id="ortu-hasil-cek"')
    posisi = [html.index(p) for p in penanda]
    assert posisi == sorted(posisi) and len(set(posisi)) == 3


def test_halaman_tanpa_les_dan_catatan_sama_dengan_sebelumnya():
    tanpa = halaman.halaman_isi(_data(), False, tautan_paket=True).decode()
    assert 'id="ortu-les-berikutnya"' not in tanpa and 'id="ortu-catatan-les"' not in tanpa



# --- Paket selesai: perubahan selama paket + cek ulang (mockup 28 Nov) -----------------------------------------

SELESAI = {"hadir": 7, "total": 8, "materi": ["Bilangan dasar", "Pecahan"], "catatan_guru": "Raka <b>rajin</b>.",
           "cek_ulang": "/murid/cek-ulang"}


def test_kartu_selesai_memuat_perubahan_catatan_guru_dan_cek_ulang():
    html = kartu.kartu_selesai(_les_privat(sesi_selesai=8, berikutnya=None), "Raka", pilihan_lain=False, kelas=None, selesai=SELESAI)
    assert "Perubahan Raka selama 8 sesi" in html and "Hadir 7 dari 8 sesi." in html
    assert "<li>Bilangan dasar</li>" in html and "<li>Pecahan</li>" in html
    assert "Raka &lt;b&gt;rajin&lt;/b&gt;." in html and "<b>rajin</b>" not in html
    assert 'href="/murid/cek-ulang">Mulai cek ulang</a>' in html
    assert "Angka pastinya terlihat setelah cek ulang." in html


def test_kartu_selesai_tanpa_cek_ulang_di_jalur_tautan_dan_tanpa_data_seperti_lama():
    tanpa = kartu.kartu_selesai(_les_privat(sesi_selesai=8, berikutnya=None), "Raka", pilihan_lain=False, kelas=None,
                                selesai={**SELESAI, "cek_ulang": None})
    assert "Mulai cek ulang" not in tanpa and "Perubahan Raka" in tanpa
    lama = kartu.kartu_selesai(_les_privat(sesi_selesai=8, berikutnya=None), "Raka", pilihan_lain=False, kelas=None)
    assert "Perubahan" not in lama and "Mulai cek ulang" not in lama


def test_halaman_dengan_kartu_les_tidak_menggandakan_kartu_kelas_aktif():
    html = halaman.halaman_isi(_data(), False, tautan_paket=True, les=_les_mini()).decode()
    assert 'id="ortu-les-berikutnya"' in html and "Kelas sedang diikuti" not in html
