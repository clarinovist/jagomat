"""Kode tagihan/order mentah tidak tampil di daftar admin bila nama anak sudah menjelaskan barisnya.

Kotak masuk, jejak halaman Tagihan, daftar tunggu dan anggota Mini Class. Kode lengkap tetap ada di halaman Tagihan
(Ringkasan, bisa disalin) dan di href tautan; yang diuji di sini teks yang terlihat admin.
"""
import re
import sqlite3

import admin_pembayaran_pages as masuk
import admin_pembayaran_semua as S
import admin_tagihan_pages as tagihan
import jadwal_admin_http as jah
import jadwal_admin_pages as ui
import jadwal_tunggu_mini as jtg

KOR = "kor_" + "95ea" * 8
KOR_LAIN = "kor_" + "d50b" * 8
TOKEN = {"csrf": "c", "tinjauan": "t"}
GURU = {"akun_" + "9" * 32: "guru-satu"}


def _teks_terlihat(html: str) -> str:
    """Buang atribut href/value/title supaya yang tersisa teks dan atribut yang dibaca mata."""
    return re.sub(r'\s(?:href|value|title)="[^"]*"', "", html)


def test_kotak_masuk_sel_anak_dengan_kode_tagihan_pendek():
    baris = S.BarisBayar(S.JENIS_KELAS, KOR, 300007, S.S_MENUNGGU, "2026-12-06T01:00:00",
                         siswa_id=12, nama_anak="Sinta")
    sel = masuk._sel_anak(baris)
    assert "Sinta" in sel and "#12" in sel
    assert "kor_95ea" in sel  # kode pendek tampil lagi (keputusan 8 Des)
    assert KOR not in sel and ("95ea" * 8) not in sel  # kode order 32 karakter tidak mentah


def test_jejak_tagihan_dengan_kode_pendek():
    isi = tagihan.jejak(KOR)
    assert "Tagihan kor_95ea" in isi and KOR not in isi
    assert "kor_" not in tagihan.jejak() and "Tagihan" in tagihan.jejak()


def _entri(i, oid):
    return jtg.EntriAdmin(i, oid, "2026-12-01T02:00:00", i, False)


def test_daftar_tunggu_menampilkan_nama_anak_bukan_kode_order():
    isi = ui.blok_tunggu((_entri(1, KOR), _entri(2, KOR_LAIN)), {}, siswa={KOR: 12, KOR_LAIN: 13},
                         nama_anak={12: "Sinta <b>"})
    assert "Sinta &lt;b&gt;" in isi and "(#12)" not in isi and "<b>" not in isi
    assert "Anak #13" in isi
    assert 'data-l="Anak"' in isi and 'data-l="Order"' not in isi
    assert "kor_" not in _teks_terlihat(isi)


def test_daftar_tunggu_jatuh_ke_kode_ringkas_bila_anak_tak_terbaca():
    isi = ui.blok_tunggu((_entri(1, KOR),), {})
    assert "95ea" in isi


def test_tab_anggota_kode_order_hanya_di_tautan():
    detail = {"kelompok": {"id": "klp_" + "a" * 32, "paket": "mini", "nama": "Mini A", "lokasi": "Ruang 1",
                           "guru_id": "akun_" + "9" * 32, "kuota": 5},
              "anggota": [{"order_id": KOR, "siswa_id": 12, "paket": "mini", "berakhir": "2026-12-20T10:00:00"}],
              "sesi": [], "terisi": 1}
    isi = ui.halaman_kelompok(detail, GURU, {"ubah": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN},
                              nama_anak={12: "Sinta"}, tab="anggota")
    assert "Sinta" in isi and "(#12)" not in isi and ui.COPY_LIHAT_TAGIHAN in isi
    assert "/admin/kelas/verifikasi?order=" + KOR in isi
    assert "kor_" not in _teks_terlihat(isi)


def test_siswa_per_order_batch_dan_abaikan_order_tak_dikenal():
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE kelas_order (id TEXT PRIMARY KEY, siswa_id INTEGER)")
    kon.executemany("INSERT INTO kelas_order VALUES (?, ?)", [(KOR, 12), (KOR_LAIN, None)])
    assert jah.siswa_per_order(kon, [KOR, KOR_LAIN, "kor_" + "0" * 32]) == {KOR: 12}
    assert jah.siswa_per_order(kon, []) == {}
