"""Kontrak papan "Hari ini" (P1): kartu K6, pengelompokan antrean, keadaan kosong/galat, dan satu angka.

Data sintetis di DB sementara (bukan DB asli). Modul yang diuji hanya membaca: tidak ada tulis domain.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

import admin_antrean_izin as antrean_izin
import admin_antrean_pages as AP
import admin_hari_ini as H
import admin_pages
import admin_store
import admin_transfer_menunggu as menunggu
import database
import guru_izin
import guru_jadwal_tetap_dasar
import guru_pengganti_tawar
import harian_langganan_putusan as hp
import harian_langganan_store as hs
import jadwal_private_dasar
import kelas_kit as kk
from admin_transfer_kit import login_admin, minta_admin
from kelas_kit import db_kelas, kon_kelas  # noqa: F401
from pesanan_kit import buat as peta_buat, terapkan as peta_terapkan
from pesanan_http_kit import jam, keluarga, server, tertutup  # noqa: F401
from pesanan_transfer_http_kit import transfer  # noqa: F401

UTC = timezone.utc
SEKARANG = datetime(2026, 12, 2, 5, 0, tzinfo=UTC).timestamp()  # 2 Des 2026 12.00 WIB
ADMIN = "admin_sintetis"


@pytest.fixture
def belajar(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    with database.buka(jalur) as kon:
        yield kon


def _anak(kon, nama="Anak Uji"):
    siswa = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'guru')", (nama,)).lastrowid
    kon.commit()
    return siswa


def _baku(epoch) -> str:
    return datetime.fromtimestamp(epoch, UTC).strftime("%Y-%m-%dT%H:%M:%S")


def _harian_lunas(kon, dibuat, unggah, putus, nama="Anak Uji"):
    siswa = _anak(kon, nama)
    tagihan = hs.buat_tagihan(kon, siswa, "bulanan", dibuat)
    bukti = hs.catat_bukti(kon, siswa, "image/png", 100, "%064x" % (siswa + 1), "%032x" % (siswa + 1), unggah)
    hp.setujui(kon, tagihan["order_id"], ADMIN, putus, bukti_dilihat=bukti["bukti_id"])
    return tagihan


def _akses_mentah(kon, siswa, paket, berakhir, n):
    """Satu baris kelas_akses lengkap tanpa lewat hitungan bulan domain, untuk batas sisa hari."""
    oid = kk.sisip_order(kon, n, siswa=siswa, paket=paket)
    kk.sisip_tagihan(kon, oid)
    bukti = kk.sisip_bukti(kon, oid, n)
    verifikasi = kk.sisip_verifikasi(kon, oid, bukti)
    kon.execute(
        "INSERT INTO kelas_akses(order_id,siswa_id,verifikasi_id,mulai,berakhir,dibuat) VALUES(?,?,?,?,?,?)",
        (oid, siswa, verifikasi, "2026-01-01T00:00:00", berakhir, "2026-01-01T00:00:00"))
    kon.commit()


# --- fungsi murni -----------------------------------------------------------------------------


def test_dalam_bulan_wib_memakai_tanggal_wib_bukan_tanggal_utc():
    # 1 Des 2026 00.30 WIB = 30 Nov 2026 17.30 UTC: masih bulan berjalan walau UTC bulan lalu.
    assert H.dalam_bulan_wib("2026-11-30T17:30:00", SEKARANG) is True
    # 30 Nov 2026 23.30 WIB = 30 Nov 2026 16.30 UTC: satu hari sebelum awal bulan WIB.
    assert H.dalam_bulan_wib("2026-11-30T16:30:00", SEKARANG) is False
    assert H.dalam_bulan_wib("2026-12-01T00:00:00", SEKARANG) is True
    assert H.dalam_bulan_wib(None, SEKARANG) is False
    assert H.dalam_bulan_wib("tidak-sah", SEKARANG) is False


def test_hitung_pemasukan_hanya_lunas_bulan_berjalan_dan_rupiah_utuh():
    pasangan = (
        (49_000, "2026-11-30T17:30:00"),   # 1 Des 00.30 WIB, ikut
        (39_000, "2026-12-01T18:00:00"),   # 2 Des 01.00 WIB, ikut
        (640_000, "2026-11-30T16:30:00"),  # 30 Nov 23.30 WIB, tidak ikut
        (None, "2026-12-01T10:00:00"),     # nominal hilang tidak dihitung
    )
    assert H.hitung_pemasukan(pasangan, SEKARANG) == (88_000, 2)


def test_hitung_paket_batas_tujuh_hari_termasuk_dan_delapan_tidak():
    kini = datetime.fromtimestamp(SEKARANG, UTC)
    tujuh = (kini + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%S")
    delapan = (kini + timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%S")
    lalu = (kini - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")
    daftar = (
        ("private", tujuh),
        ("mini", delapan),
        ("mini", lalu),
    )
    assert H.hitung_paket(daftar, SEKARANG) == (2, 1, 1, 1)


# --- pembaca kartu dengan ledger sintetis -----------------------------------------------------


def test_kartu_pemasukan_menjumlah_tiga_jenis_bulan_wib_berjalan(db_kelas, kon_kelas, belajar):
    # Peta: satu lunas 1 Des 00.30 WIB (ikut), satu 30 Nov 23.30 WIB (tidak ikut).
    masuk = peta_buat(kon_kelas, 1, siswa=1, sekarang="2026-11-30T17:30:00")
    peta_terapkan(kon_kelas, masuk, 1, sekarang="2026-11-30T17:30:00", transaction_id="trx-masuk")
    keluar = peta_buat(kon_kelas, 2, siswa=2, sekarang="2026-11-30T16:30:00")
    peta_terapkan(kon_kelas, keluar, 2, sekarang="2026-11-30T16:30:00", transaction_id="trx-keluar")
    # Latihan Harian: lunas 2 Des 01.00 WIB (ikut).
    harian = _harian_lunas(belajar, "2026-12-01T17:50:00", "2026-12-01T17:55:00", "2026-12-01T18:00:00")
    # Paket Belajar: lunas 2 Des 08.00 WIB (ikut) dan 30 Nov 09.00 WIB (tidak ikut).
    kelas_masuk = kk.lunas(kon_kelas, siswa=3, paket="private", n=3,
                           sekarang="2026-12-02T00:00:00", putus="2026-12-02T01:00:00")
    kk.lunas(kon_kelas, siswa=4, paket="mini", n=4,
             sekarang="2026-11-30T01:00:00", putus="2026-11-30T02:00:00")

    ringkas = H.baca(db_kelas, SEKARANG)

    harapan = 49_000 + harian["nominal_transfer"] + kelas_masuk.total
    assert ringkas.pemasukan.nilai == harapan
    assert ringkas.pemasukan.keterangan == "3 pembayaran lunas"


def test_kartu_paket_aktif_dan_habis_tujuh_hari_dari_akses_sintetis(db_kelas, kon_kelas):
    kini = datetime.fromtimestamp(SEKARANG, UTC)
    tujuh = (kini + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%S")
    delapan_satu_detik = (kini + timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%S")
    tiga = (kini + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%S")
    lalu = (kini - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")
    _akses_mentah(kon_kelas, 1, "private", tujuh, 1)
    _akses_mentah(kon_kelas, 2, "mini", delapan_satu_detik, 2)
    _akses_mentah(kon_kelas, 3, "mini", tiga, 3)
    _akses_mentah(kon_kelas, 4, "private", lalu, 4)

    ringkas = H.baca(db_kelas, SEKARANG)

    assert ringkas.paket_aktif.nilai == 3  # private tepat 7 hari + dua mini
    assert ringkas.paket_aktif.keterangan == "1 Private · 2 Mini Class"
    assert ringkas.paket_habis.nilai == 2  # tepat 7 hari ikut, 8 hari tidak
    assert ringkas.paket_habis.tautan == "/admin?section=siswa"


def test_sumber_gagal_menjadi_setrip_bukan_nol(db_kelas, monkeypatch):
    def gagal(*_a, **_k):
        raise admin_store.StoreBelumSiap("sumber sibuk")

    monkeypatch.setattr(H.bayar, "baca", gagal)
    ringkas = H.baca(db_kelas, SEKARANG)
    assert ringkas.pemasukan.nilai is None
    isi = H.render(ringkas, antrean=AP.AntreanAdmin())
    assert "<strong>—</strong><span>belum terbaca</span>" in isi
    assert "Rp0" not in isi


# --- pengelompokan dan render antrean ----------------------------------------------------------


def _item(judul, jalur, tingkat="tinjau", umur=None, cta="Buka"):
    return AP.ItemAntrean(tingkat, judul, "Keterangan sintetis.", jalur, cta, umur_hari=umur)


def test_kelompokkan_memakai_lima_grup_tanpa_menambah_atau_menghapus_item():
    butir = (
        _item("T", "/admin/pesanan/verifikasi?order=ord_1"),
        _item("P", "/admin/kelas/penempatan-murid"),
        _item("Paket Mini Class anak #2 belum diperpanjang", "/admin/kelas"),
        _item("2 pertemuan lewat tanpa jurnal", "/admin/kelas"),
        _item("G", "/admin?section=guru&status=belum_lembaga"),
        _item("A", "#login-perlu-perhatian"),
        _item("S", "/admin/sakelar#kesiapan"),
        _item("O", "/admin?section=perhatian"),
        _item("W", "/admin/kelas/pesan-wa"),
        _item("PV", "/admin/kelas/private"),
    )
    grup = H.kelompokkan(butir)
    assert [judul for _kunci, judul, _jalur, _butir in grup] == [
        "Bukti transfer", "Penempatan", "Pesan WhatsApp", "Guru", "Sistem"]
    jumlah = sum(len(isi) for _kunci, _judul, _jalur, isi in grup)
    assert jumlah == len(butir)  # tidak ada item yang hilang atau digandakan
    per_kunci = {kunci: [i.judul for i in isi] for kunci, _judul, _jalur, isi in grup}
    assert per_kunci["penempatan"] == ["P", "Paket Mini Class anak #2 belum diperpanjang", "A", "PV"]
    assert per_kunci["pesan"] == ["W"]
    assert per_kunci["guru"] == ["2 pertemuan lewat tanpa jurnal", "G"]
    assert per_kunci["sistem"] == ["S", "O"]


def test_pesan_wa_tidak_pernah_jatuh_ke_penempatan():
    assert H.grup_item(_item("W", "/admin/kelas/pesan-wa")) == "pesan"
    assert H.grup_item(_item("W", "/admin/kelas/pesan-wa?status=tertahan")) == "pesan"
    assert H.grup_item(_item("P", "/admin/kelas/penempatan-murid")) == "penempatan"


def test_setiap_hasil_grup_item_adalah_kunci_yang_ada_di_grup():
    jalur = (
        "/admin/pesanan/verifikasi?order=ord_1", "/admin/pesanan?status=belum_bayar", "/admin/kelas/pesan-wa",
        "/admin/kelas/private", "/admin/kelas", "/admin/kelas/penempatan-murid", "/admin/jadwal/kapasitas",
        "/admin/jadwal/pengganti", "/admin?section=guru&status=belum_lembaga", "#login-perlu-perhatian",
        "/admin?section=siswa&status=perlu_perhatian", "/admin/sakelar#kesiapan", "/admin?section=perhatian", "",
    )
    kunci = {k for k, _judul, _jalur in H.GRUP}
    hasil = {H.grup_item(_item("x", j)) for j in jalur}
    assert hasil <= kunci


def test_izin_tawaran_dan_laporan_sesi_masuk_grup_guru():
    guru = {H.grup_item(_item("x", j)) for j in ("/admin/jadwal/kapasitas", "/admin/jadwal/pengganti",
                                                 "/admin?section=guru&status=belum_lembaga")}
    assert guru == {"guru"}
    assert H.grup_item(_item("2 pertemuan lewat tanpa jurnal", "/admin/kelas")) == "guru"
    assert H.grup_item(_item("Paket Mini Class belum diperpanjang", "/admin/kelas")) == "penempatan"


def test_akun_lebur_ke_penempatan_dan_tidak_ada_grup_akun():
    assert "akun" not in {k for k, _judul, _jalur in H.GRUP}
    for jalur in ("#login-perlu-perhatian", "/admin?section=siswa&status=perlu_perhatian",
                  "/admin?section=keluarga"):
        assert H.grup_item(_item("x", jalur)) == "penempatan"


def test_render_maksimal_empat_baris_per_grup_dan_tombol_lihat_semua():
    bukti = tuple(_item("Bukti %d" % n, "/admin/pesanan/verifikasi?order=ord_%d" % n,
                        tingkat="mendesak", umur=2) for n in range(1, 6))
    antrean = AP.AntreanAdmin(item=bukti, semua=bukti, total=len(bukti), mendesak=len(bukti))
    isi = H.render(H.RingkasHariIni(), antrean=antrean)
    assert 'Bukti transfer <span class="admin-prioritas-jumlah">(5)</span>' in isi
    assert isi.count('<li class="admin-antrean-item">') == 4
    assert "Lihat semua 5" in isi
    assert "1 lainnya, terlama di atas." in isi
    assert "lewat 24 jam · 2 hari" in isi
    assert '<span aria-hidden="true">●</span> Mendesak' in isi


def test_cta_mendesak_teal_penuh_lainnya_bergaris_seperti_mockup():
    butir = (
        _item("Bukti", "/admin/pesanan/verifikasi?order=ord_1", tingkat="mendesak", cta="Periksa bukti"),
        _item("Tempat", "/admin/kelas/penempatan-murid", tingkat="penting", cta="Tempatkan"),
        _item("Belum bayar", "/admin/pesanan?status=belum_bayar", tingkat="tinjau", cta="Lihat daftar"),
    )
    antrean = AP.AntreanAdmin(item=butir, semua=butir, total=len(butir), mendesak=1)
    isi = H.render(H.RingkasHariIni(), antrean=antrean)
    assert '<a class="admin-tombol" href="/admin/pesanan/verifikasi?order=ord_1">Periksa bukti</a>' in isi
    assert '<a class="admin-antrean-cta" href="/admin/kelas/penempatan-murid">Tempatkan</a>' in isi
    assert '<a class="admin-antrean-cta" href="/admin/pesanan?status=belum_bayar">Lihat daftar</a>' in isi


def test_izin_guru_menunggu_dan_tanpa_pengganti_teal_penuh_tawaran_tetap_bergaris(monkeypatch):
    import admin_antrean_izin as izin
    monkeypatch.setattr(izin, "jumlah_izin_menunggu", lambda: 1)
    monkeypatch.setattr(izin, "jumlah_izin_tanpa_pengganti", lambda _s: 2)
    monkeypatch.setattr(izin, "jumlah_tawaran_belum_dijawab", lambda: 3)
    monkeypatch.setattr(izin, "jumlah_tawaran_lewat_ingat", lambda _s: 1)
    butir = izin.butir_guru(0.0)
    assert [i.utama for i in butir] == [True, True, False, False]
    antrean = AP.AntreanAdmin(item=butir, semua=butir, total=len(butir))
    isi = H.render(H.RingkasHariIni(), antrean=antrean)
    assert isi.count('<a class="admin-tombol" href="/admin/jadwal/kapasitas#h-pengajuan">') == 2
    assert isi.count('<a class="admin-antrean-cta" href="/admin/jadwal/kapasitas#h-pengajuan">') == 1
    assert '<a class="admin-antrean-cta" href="/admin/jadwal/pengganti">Lihat</a>' in isi


def test_lihat_semua_memakai_jumlah_grup_lengkap_bukan_batas_baris():
    bukti = tuple(_item("Bukti %d" % n, "/admin/pesanan/verifikasi?order=ord_%d" % n, tingkat="mendesak")
                  for n in range(AP.BATAS_BARIS + 10))
    antrean = AP.AntreanAdmin(item=bukti[:AP.BATAS_BARIS], semua=bukti, total=len(bukti))
    isi = H.render(H.RingkasHariIni(), antrean=antrean)
    assert 'Bukti transfer <span class="admin-prioritas-jumlah">(60)</span>' in isi
    assert "Lihat semua 60" in isi
    assert "56 lainnya, terlama di atas." in isi


def test_render_kosong_memakai_pola_kosong_dan_galat_memakai_alert():
    kosong = H.render(H.RingkasHariIni(), antrean=AP.AntreanAdmin())
    assert "Antrean beres" in kosong
    assert "Tidak ada bukti, penempatan, atau pesan yang menunggu. Angka di menu ikut nol." in kosong
    galat = H.render(H.RingkasHariIni(), antrean=None, galat_antrean=True)
    assert 'role="alert"' in galat and "Antrean tidak bisa dimuat" in galat
    assert 'href="/admin">Coba lagi' in galat
    assert "admin-antrean-item" not in galat


def test_satu_angka_kepala_sama_dengan_lencana_menu():
    antrean = AP.AntreanAdmin(item=(_item("A", "/admin/pesanan/verifikasi?order=ord_1"),),
                              semua=(_item("A", "/admin/pesanan/verifikasi?order=ord_1"),), total=7)
    sinyal = AP.sinyal_dari(antrean)
    assert sinyal.total == antrean.total == 7
    kalimat = H.subjudul(SEKARANG, sinyal.total)
    assert kalimat.endswith("2 Desember 2026 · 7 hal menunggu keputusan")
    halaman = admin_pages.halaman_admin(
        "ringkasan", H.render(H.RingkasHariIni(), antrean=antrean), pengguna="Pengelola", sinyal=sinyal,
    ).decode()
    assert ">7<span class=\"admin-sr\"> hal menunggu keputusan</span>" in halaman
    assert H.subjudul(SEKARANG, 0).endswith("tidak ada yang menunggu")
    assert H.subjudul(SEKARANG, 0, galat=True).endswith("2 Desember 2026")


def test_halaman_menampilkan_kondisi_layanan_dan_sakelar_fitur():
    isi = H.render(H.RingkasHariIni(), antrean=AP.AntreanAdmin(),
                   status_layanan={"Pendaftaran": ("Pendaftaran dibuka", "baik")})
    assert "Kondisi layanan" in isi
    assert admin_pages  # modul frame tetap dipakai halaman
    assert 'class="admin-chip admin-chip-baik">Pendaftaran dibuka</span>' in isi
    assert 'href="/admin/sakelar">Sakelar fitur' in isi


def test_section_perhatian_dialihkan_303_ke_hari_ini(transfer):
    admin = login_admin(transfer)
    kode, _isi, tajuk = minta_admin(transfer, "/admin?section=perhatian", admin)
    assert kode == 303 and tajuk["Location"] == "/admin"


def test_http_galat_antrean_menyembunyikan_lencana_dan_menampilkan_alert(transfer, monkeypatch):
    import admin_antrean

    def gagal(*_a, **_k):
        raise admin_store.StoreBelumSiap("antrean sibuk")

    monkeypatch.setattr(admin_antrean, "kumpulkan", gagal)
    admin = login_admin(transfer)
    kode, isi, _header = minta_admin(transfer, "/admin", admin)
    assert kode == 200
    assert "Antrean tidak bisa dimuat" in isi and 'role="alert"' in isi
    assert 'href="/admin">Coba lagi' in isi
    assert "supaya tidak tampil nol yang keliru" in isi
    assert "Basis data pembayaran sibuk" in isi and "Cadangan belum terbaca" not in isi
    assert '<span class="admin-chip admin-chip-bahaya">Basis data pembayaran sibuk</span>' in isi
    assert 'admin-nav-badge">' not in isi


@pytest.mark.parametrize("galat", [
    sqlite3.OperationalError("database is locked"),
    jadwal_private_dasar.GalatJadwalPrivate("berkas sintetis rusak"),
    guru_jadwal_tetap_dasar.GalatTetap(guru_jadwal_tetap_dasar.KIND_UMUM, "berkas sintetis rusak"),
    guru_pengganti_tawar.GalatTawaran("berkas sintetis rusak"),
], ids=["sqlite", "jadwal_private", "jadwal_tetap", "tawaran_pengganti"])
def test_http_galat_sumber_guru_tidak_menjatuhkan_halaman_hari_ini(transfer, monkeypatch, galat):
    def gagal(**_k):
        raise galat

    monkeypatch.setattr(guru_izin, "izin_menunggu", gagal)
    admin = login_admin(transfer)
    kode, isi, _header = minta_admin(transfer, "/admin", admin)
    assert kode == 200
    assert "Antrean tidak bisa dimuat" not in isi
    assert "Kondisi layanan" in isi


def test_render_kartu_paket_terbaca_tidak_mencampur_angka_dan_belum_terbaca(db_kelas, kon_kelas):
    kini = datetime.fromtimestamp(SEKARANG, UTC)
    tiga = (kini + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%S")
    _akses_mentah(kon_kelas, 1, "private", tiga, 1)

    ringkas = H.baca(db_kelas, SEKARANG)
    isi = H.render(ringkas, antrean=AP.AntreanAdmin())

    assert ringkas.paket_aktif.nilai == 1 and ringkas.paket_habis.nilai == 1
    kartu_aktif = isi.split("<h2>Paket aktif</h2>", 1)[1].split("</article>", 1)[0]
    kartu_habis = isi.split("<h2>Paket habis ≤ 7 hari</h2>", 1)[1].split("</article>", 1)[0]
    assert "<strong>1</strong>" in kartu_aktif and "belum terbaca" not in kartu_aktif
    assert "<strong>1</strong>" in kartu_habis and "belum terbaca" not in kartu_habis


def test_paket_aktif_dan_habis_sama_sama_setrip_bila_sumber_gagal(db_kelas, kon_kelas, monkeypatch):
    def gagal(*_a, **_k):
        raise admin_store.StoreBelumSiap("kelas belum siap")

    monkeypatch.setattr(H, "_baca_paket", gagal)
    monkeypatch.setattr(H.bayar, "baca", lambda *_a, **_k: ((), ()))

    ringkas = H.baca(db_kelas, SEKARANG)
    isi = H.render(ringkas, antrean=AP.AntreanAdmin())

    assert ringkas.paket_aktif.nilai is None and ringkas.paket_habis.nilai is None
    assert isi.count("<strong>—</strong><span>belum terbaca</span>") == 2
    assert "<strong>0</strong>" not in isi


FORM_SUDAH = ('<form method="post" action="/admin/kelas/pesan-wa/guru" class="admin-form-pendek">'
              '<button class="admin-tombol admin-tombol-kecil" type="submit">Sudah saya hubungi</button></form>')


def _murid_baru(kunci="serah:7"):
    return AP.ItemAntrean("penting", "Murid baru belum dibuka guru · Anak Uji → Guru Budi", "Kalimat uji.",
                          "/admin/kelas/pesan-wa", "Ingatkan guru", umur_hari=2, kunci_tandai=kunci)


def test_murid_baru_memakai_tombol_sudah_saya_hubungi_dan_tautan_tetap_bergaris():
    # Arrange
    antrean = AP.AntreanAdmin(item=(_murid_baru(),), semua=(_murid_baru(),), total=1)

    # Act
    html = H.render(H.RingkasHariIni(), antrean=antrean, tandai_guru={"serah:7": FORM_SUDAH})

    # Assert
    assert FORM_SUDAH in html
    assert html.index(FORM_SUDAH) < html.index('class="admin-antrean-cta" href="/admin/kelas/pesan-wa">Ingatkan guru')


def test_tanpa_token_murid_baru_hanya_menyisakan_tautan():
    antrean = AP.AntreanAdmin(item=(_murid_baru(),), semua=(_murid_baru(),), total=1)
    html = H.render(H.RingkasHariIni(), antrean=antrean)
    assert "<form" not in html
    assert "Ingatkan guru" in html


def test_tombol_hanya_untuk_butir_yang_punya_kunci_dan_token():
    assert H._tombol_tandai(_murid_baru("serah:8"), {"serah:7": FORM_SUDAH}) == ""
    assert H._tombol_tandai(_murid_baru("serah:7"), {"serah:7": FORM_SUDAH}) == FORM_SUDAH
    assert H._tombol_tandai(_item("T", "/admin/pesanan/verifikasi?order=ord_1"), {"": FORM_SUDAH}) == ""


def test_pengajuan_jadwal_private_masuk_penempatan_bukan_grup_terpisah():
    assert H.grup_item(_item("PV", "/admin/kelas/private")) == "penempatan"
    assert "jadwal" not in {kunci for kunci, _judul, _jalur in H.GRUP}


def test_grup_guru_menuju_ketersediaan_dan_tombol_buka_grup():
    guru = tuple(_item("Guru %d" % n, "/admin?section=guru&status=belum_lembaga", tingkat="penting", umur=2)
                 for n in range(1, 6))
    antrean = AP.AntreanAdmin(item=guru, semua=guru, total=len(guru), mendesak=0)
    isi = H.render(H.RingkasHariIni(), antrean=antrean)
    assert '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/jadwal/kapasitas">Lihat semua 5</a>' in isi
    assert '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/jadwal/kapasitas">Buka Guru</a>' in isi


def test_cta_izin_dan_tawaran_guru_ikut_mockup(monkeypatch):
    monkeypatch.setattr(antrean_izin, "jumlah_izin_tanpa_pengganti", lambda _sekarang: 1)
    monkeypatch.setattr(antrean_izin, "jumlah_tawaran_belum_dijawab", lambda: 1)
    monkeypatch.setattr(antrean_izin, "jumlah_tawaran_lewat_ingat", lambda _sekarang: 0)

    butir = antrean_izin.butir_guru(SEKARANG, menunggu=1)

    assert [item.cta for item in butir] == ["Tinjau", "Cari pengganti", "Lihat"]
    assert butir[2].jalur == antrean_izin.JALUR_PENGGANTI


def test_cta_tawaran_lewat_batas_dan_izin_menuju_perlu_keputusan(monkeypatch):
    monkeypatch.setattr(antrean_izin, "jumlah_izin_tanpa_pengganti", lambda _sekarang: 0)
    monkeypatch.setattr(antrean_izin, "jumlah_tawaran_belum_dijawab", lambda: 2)
    monkeypatch.setattr(antrean_izin, "jumlah_tawaran_lewat_ingat", lambda _sekarang: 1)

    butir = antrean_izin.butir_guru(SEKARANG, menunggu=0)

    assert [item.cta for item in butir] == ["Cari pengganti", "Lihat"]
    assert butir[0].jalur == antrean_izin.JALUR_PERLU_KEPUTUSAN
