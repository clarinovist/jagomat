"""Kartu Peta di halaman orang tua (F1, Usulan A + A2): kartu gelap sebelum bayar dan blok setelah lunas.

Data sintetis; murni render (`_blok_pesanan`, `halaman_isi`) kecuali tes baca harga dan nominal yang memakai
monkeypatch atau SQLite memori. Tanpa jaringan dan tanpa DB admin nyata.
"""
from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from dataclasses import replace

import admin_store_core
import funnel_pages
import harga
import harian_langganan_ringkas
import orang_tua_data
import orang_tua_http
import orang_tua_pages as halaman
import pesanan_pages
import purna
from orang_tua_data import DataOrangTua
from pesanan_murid_kit import KEADAAN_TERLAMBAT
from pesanan_transfer_pages import rupiah

HARGA = {"private": 640000, "mini": 300000}
KEADAAN_AKTIF = replace(KEADAAN_TERLAMBAT, terbit=None, voucher=purna.VOUCHER_AKTIF)
KEADAAN_KEDALUWARSA = replace(KEADAAN_TERLAMBAT, terbit=None, voucher=purna.VOUCHER_KEDALUWARSA)
RUTE_BAYAR = "/murid/pesanan"
# Rute pilih paket (kartu kecil sebelum bayar). Kartu Belajar dengan guru memakai RUTE_RINGKASAN per kelas (8 Des).
RUTE_PAKET = "/murid/paket/pilih"
RUTE_RINGKASAN = "/murid/paket/ringkasan"
RUTE_LANGGANAN = "/murid/langganan"
STATUS_BUTUH_BAYAR = (pesanan_pages.STATUS_BELUM_BAYAR, pesanan_pages.STATUS_KEDALUWARSA, pesanan_pages.STATUS_DITOLAK)
STATUS_TANPA_BAYAR_LAGI = (pesanan_pages.STATUS_MENUNGGU_VERIFIKASI, pesanan_pages.STATUS_PERLU_DIPERIKSA,
                           pesanan_pages.STATUS_DIREFUND)


def _sebelum_bayar(**kwargs) -> str:
    return halaman._blok_pesanan(None, True, **kwargs)


def _lunas(*, purna_=KEADAAN_AKTIF, terbit=True, **kwargs) -> str:
    return halaman._blok_pesanan(pesanan_pages.STATUS_SUDAH_DIBAYAR, True, purna_, terbit, **kwargs)


# --- Sebelum bayar: kartu gelap ---------------------------------------------------------------

def test_sebelum_bayar_menampilkan_harga_dan_satu_tombol_utama_ke_pesanan():
    html = _sebelum_bayar()
    assert 'id="ortu-pesanan"' in html and "Peta Kemampuan" in html
    assert "Rp49.000" in html and "sekali bayar" in html
    assert "Bukan langganan. Tidak ada tagihan bulan depan." in html
    assert f'href="{RUTE_BAYAR}">Buka Peta Kemampuan · Rp49.000</a>' in html
    assert html.count('class="ceria-tombol"') == 1


def test_sebelum_bayar_tanpa_form_button_atau_input():
    html = _sebelum_bayar(tautan_paket=True, harga_kelas=HARGA)
    assert "<form" not in html and "<button" not in html and "<input" not in html


def test_sebelum_bayar_memuat_kalimat_resmi_tidak_dapat_dikembalikan_harfiah_dari_funnel():
    kalimat = "Laporan langsung terbit setelah pembayaran terverifikasi, jadi pembayaran tidak dapat dikembalikan."
    assert funnel_pages.COPY_PEMBATALAN_BUTIR[0][0].strip() == kalimat
    assert kalimat in _sebelum_bayar()


def test_sebelum_bayar_tanpa_tautan_kelas_atau_langganan_walau_paket_dan_langganan_aktif():
    # Satu pintu per kartu: kelas dan langganan dibuka lewat kartu yang sudah ada di halaman, bukan dari kartu gelap.
    html = _sebelum_bayar(tautan_paket=True, harga_kelas=HARGA)
    assert "Lihat kelas" not in html and "Langganan" not in html
    assert f'href="{RUTE_PAKET}"' not in html and f'href="{RUTE_LANGGANAN}"' not in html


def test_status_butuh_bayar_memakai_kartu_gelap_dengan_lencana_status_tanpa_kalimat_qris():
    for status in STATUS_BUTUH_BAYAR:
        html = halaman._blok_pesanan(status, True)
        assert "Buka Peta Kemampuan · Rp49.000" in html, status
        assert pesanan_pages.COPY_STATUS[status][0] in html, status
        assert "QRIS" not in html, status


def test_kedaluwarsa_dan_ditolak_menampilkan_kalimat_status_di_kartu_gelap():
    for status in (pesanan_pages.STATUS_KEDALUWARSA, pesanan_pages.STATUS_DITOLAK):
        html = halaman._blok_pesanan(status, True)
        assert pesanan_pages.COPY_STATUS[status][1] in html, status


def test_belum_bayar_tanpa_kalimat_status_karena_kalimatnya_memuat_qris():
    html = halaman._blok_pesanan(pesanan_pages.STATUS_BELUM_BAYAR, True)
    assert pesanan_pages.COPY_STATUS[pesanan_pages.STATUS_BELUM_BAYAR][1] not in html


def test_status_tanpa_bayar_lagi_tetap_kartu_status_tanpa_tawaran_beli():
    for status in STATUS_TANPA_BAYAR_LAGI:
        html = halaman._blok_pesanan(status, True)
        assert "Buka Peta Kemampuan" not in html and "Rp49.000" not in html, status
        assert "Lihat status pembayaran" in html and html.count("<a ") == 1, status


# --- Setelah lunas: A2 ------------------------------------------------------------------------

def test_lunas_terbit_menampilkan_chip_dan_tautan_ke_halaman_peta():
    html = _lunas(terbit=True)
    assert "Lunas · laporan terbit" in html
    assert 'href="/murid/orang-tua/peta">Buka laporan lengkap' in html


def test_lunas_belum_terbit_tanpa_chip_dan_tanpa_tautan_ke_peta():
    html = _lunas(purna_=KEADAAN_AKTIF, terbit=False)
    assert "Lunas · laporan terbit" not in html and "/murid/orang-tua/peta" not in html and "#ortu-peta" not in html
    assert "Pembayaran diterima. Laporan sedang disiapkan." in html


def test_lunas_dengan_nominal_menampilkan_potongan_sesuai_nominal_bukan_konstanta():
    html = _lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=55000)
    # Usulan A setelah lunas (mockup 27 Nov): harga kelas dicoret menjadi harga setelah potongan nominal Peta.
    assert "Potongan Rp55.000 sudah aktif" in html
    assert f"<s>{rupiah(640000)}</s> <b>{rupiah(585000)}</b>" in html
    assert f"<s>{rupiah(300000)}</s> <b>{rupiah(245000)}</b>" in html
    assert "Rp49.000" not in html


def test_lunas_nominal_tidak_terbaca_tanpa_kalimat_potongan_tetapi_pilihan_kelas_tetap():
    html = _lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=None)
    assert "Potongan deposit" not in html and "sudah aktif" not in html and "<s>" not in html
    assert f'href="{RUTE_RINGKASAN}?kode=private"' in html


def test_lunas_voucher_tidak_aktif_atau_purna_belum_terbaca_tanpa_kalimat_potongan():
    kedaluwarsa = _lunas(purna_=KEADAAN_KEDALUWARSA, tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000)
    tanpa_purna = _lunas(purna_=None, tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000)
    assert "sudah aktif" not in kedaluwarsa and "sudah aktif" not in tanpa_purna
    assert "<s>" not in kedaluwarsa and "<s>" not in tanpa_purna


def test_lunas_tanpa_tautan_paket_tanpa_pilihan_kelas_tetapi_chip_dan_laporan_tetap():
    html = _lunas(tautan_paket=False, harga_kelas=HARGA, nominal_bayar=49000)
    assert "Lunas · laporan terbit" in html and "Buka laporan lengkap" in html
    assert f'href="{RUTE_PAKET}"' not in html and "Daftar kelas" not in html
    assert "Private" not in html and "Potongan deposit" not in html


def test_pilihan_kelas_berupa_tautan_ke_ringkasan_dengan_harga():
    html = _lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000)
    assert f'<a class="ortu-opsi-kelas-st ortu-opsi-tautan-st" href="{RUTE_RINGKASAN}?kode=private">' in html
    assert f'<a class="ortu-opsi-kelas-st ortu-opsi-tautan-st" href="{RUTE_RINGKASAN}?kode=mini">' in html
    assert "<b>Private</b>" in html and "<b>Mini Class</b>" in html
    assert rupiah(640000) in html and rupiah(300000) in html
    assert html.count('class="ortu-opsi-panah-st"') == 2


def test_pilihan_kelas_tanpa_form_button_dan_tanpa_kata_terlarang():
    html = _lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000)
    assert "<form" not in html and "<button" not in html
    # Kata terlarang dicek di teks yang terlihat saja: URL rute pilih (`/murid/paket/pilih`) ada di atribut href.
    teks_terlihat = re.sub(r'href="[^"]*"', "", html)
    assert "pilih" not in teks_terlihat and "Guru" not in html and "48 jam" not in html


def test_pilihan_kelas_galat_harga_tampil_tanpa_angka():
    html = _lunas(tautan_paket=True, harga_kelas={"private": None, "mini": None}, nominal_bayar=49000)
    assert "<b>Private</b>" in html and "<b>Mini Class</b>" in html
    assert rupiah(640000) not in html and rupiah(300000) not in html


def test_halaman_isi_meneruskan_nominal_bayar_dari_data_ke_kartu():
    data = DataOrangTua("Anak Sintetis", {"status": "belum_mulai"}, None, pesanan_pages.STATUS_SUDAH_DIBAYAR,
                        purna=KEADAAN_AKTIF, nominal_bayar=55000)
    html = halaman.halaman_isi(data, False, tautan_paket=True, harga_kelas=HARGA).decode()
    assert "Potongan Rp55.000 sudah aktif" in html


# --- Pembacaan data: nominal dan harga (tanpa DB admin nyata) ---------------------------------

def _pesanan_minimal(baris) -> sqlite3.Connection:
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE pesanan_order (order_id TEXT, akun_id TEXT, siswa_id INTEGER, rupiah INTEGER)")
    kon.executemany("INSERT INTO pesanan_order VALUES (?, ?, ?, ?)", baris)
    return kon


def test_rupiah_order_membaca_nominal_milik_akun_dan_anak_itu_saja():
    kon = _pesanan_minimal([("o1", "akun-a", 1, 49000), ("o2", "akun-b", 1, 55000)])
    try:
        assert orang_tua_data._rupiah_order(kon, "akun-a", 1) == 49000
        assert orang_tua_data._rupiah_order(kon, "akun-b", 1) == 55000
        assert orang_tua_data._rupiah_order(kon, "akun-a", 2) is None
    finally:
        kon.close()


def test_nominal_lunas_tanpa_status_sudah_dibayar_tidak_membaca_apa_pun():
    assert orang_tua_data.nominal_lunas("akun-a", 1, pesanan_pages.STATUS_BELUM_BAYAR) is None


def test_galat_baca_harga_kelas_menghasilkan_none_per_produk(monkeypatch):
    def rusak(*_args, **_kwargs):
        raise admin_store_core.StoreBelumSiap("belum dipasang")

    monkeypatch.setattr(orang_tua_http.admin_store, "buka_baca", rusak)
    assert orang_tua_http._harga_kelas() == {"private": None, "mini": None}


def test_harga_kelas_memetakan_harga_aktif_private_dan_mini(monkeypatch):
    @contextmanager
    def kon_palsu(*_args, **_kwargs):
        yield object()

    monkeypatch.setattr(orang_tua_http.admin_store, "buka_baca", kon_palsu)
    monkeypatch.setattr(harga, "harga_aktif", lambda _kon, kode: HARGA[kode])
    assert orang_tua_http._harga_kelas() == HARGA


# --- halaman penuh: satu pintu kelas, tanpa kartu kelas ganda ---------------------------------

LANGGANAN = harian_langganan_ringkas.Ringkasan("langganan", "2026-12-23T03:00:00", 2, None)


def _kartu_pesanan_dari(html: str) -> str:
    awal = html.index('id="ortu-pesanan"')
    return html[awal:html.index("</section>", awal)]


def test_halaman_penuh_lunas_dengan_paket_tanpa_tombol_daftar_kelas_dan_tanpa_kartu_kelas_ganda():
    data = DataOrangTua("Anak Sintetis", {"status": "belum_mulai"}, None, pesanan_pages.STATUS_SUDAH_DIBAYAR,
                        langganan=LANGGANAN, purna=KEADAAN_AKTIF, nominal_bayar=49000)
    html = halaman.halaman_isi(data, False, tautan_paket=True, harga_kelas=HARGA).decode()
    assert html.count(f'href="{RUTE_PAKET}"') == 0  # tombol Daftar kelas sudah dihapus dari kartu Belajar dengan guru
    assert html.count(f'href="{RUTE_RINGKASAN}?kode=') == 2  # tiap opsi kelas menaut ke ringkasan
    assert 'id="ortu-belajar-guru"' in html
    assert 'id="ortu-paket"' not in html  # kartu kelas lama tidak tampil ganda di samping blok kelas Peta


def test_halaman_penuh_belum_bayar_tanpa_tautan_kelas_atau_langganan_di_kartu_pesanan():
    data = DataOrangTua("Anak Sintetis", {"status": "belum_mulai"}, None, pesanan_pages.STATUS_BELUM_BAYAR,
                        langganan=LANGGANAN)
    html = halaman.halaman_isi(data, False, tautan_paket=True, harga_kelas=HARGA).decode()
    kartu = _kartu_pesanan_dari(html)
    assert "Buka Peta Kemampuan · Rp49.000" in kartu
    assert f'href="{RUTE_PAKET}"' not in kartu and f'href="{RUTE_LANGGANAN}"' not in kartu
    assert 'id="ortu-paket"' in html  # belum lunas: kartu kelas lama tetap menjadi pintu kelas


# --- Usulan A lengkap (mockup "Harga Peta Kemampuan" 27 Nov) ----------------------------------

HASIL_SELESAI = {"status": "selesai", "skor": 25, "ringkasan": {"kuat": [], "perlu": ["Bilangan dasar"]}}


def test_sebelum_bayar_menyambung_ke_hasil_manfaat_dan_jalur():
    html = halaman._blok_pesanan(None, True, nama_anak="Raka", hasil=HASIL_SELESAI)
    assert "Langkah berikutnya untuk Raka" in html
    assert "Skor 25 baru gambaran awal." in html and "sering salah" in html
    for poin in ("Penguasaan per materi, bukan cuma skor", "Pola salah yang paling sering muncul",
                 "Urutan materi yang perlu dilatih dulu", "Jadi potongan Rp49.000 saat lanjut kelas"):
        assert poin in html, poin
    assert html.index("Cek gratis") < html.index("Kelas private / Mini Class")
    assert html.count('class="ceria-tombol"') == 1


def test_sebelum_bayar_cek_belum_selesai_tanpa_kalimat_skor():
    html = halaman._blok_pesanan(pesanan_pages.STATUS_BELUM_BAYAR, False, nama_anak="Raka",
                                 hasil={"status": "belum_mulai"})
    assert "Skor" not in html and "Buka Peta Kemampuan · Rp49.000" in html


def test_lunas_menyebut_fokus_dari_peta_dan_guru_mulai_dari_materi_pertama():
    peta = {"isi": {"perlu_dilatih": ["Bilangan dasar", "Pecahan"]}}
    html = _lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000, nama_anak="Raka", peta=peta)
    assert "Peta Kemampuan Raka" in html and "Fokus pertama: Bilangan dasar, lalu Pecahan." in html
    assert "Guru mulai dari Bilangan dasar, sesuai Peta Kemampuan Raka." in html
    assert "1 guru untuk Raka saja" in html and "Kelas kecil, maksimal 5 anak" in html
    assert "Harga sudah termasuk potongan Rp49.000. Belajar online." in html


def test_lunas_dengan_paket_aktif_mencentang_tahap_tiga_dan_ringkasan_kelas():
    peta = {"isi": {"perlu_dilatih": ["Bilangan dasar"]}}
    paket = {"nama": "Mini Class", "rincian": "3 dari 8 sesi selesai · Selasa & Kamis, 16.00 · Kelompok Alfa"}
    html = _lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000, nama_anak="Raka", peta=peta,
                  paket_aktif=paket)
    assert html.count('class="ortu-jalur-selesai"') == 3 and "ortu-jalur-nanti" not in html
    assert "Paket aktif" in html and "Paket Mini Class" in html
    assert "3 dari 8 sesi selesai · Selasa &amp; Kamis, 16.00 · Kelompok Alfa" in html
    assert "Daftar kelas" not in html and f'href="{RUTE_PAKET}"' not in html
    assert rupiah(640000) not in html and rupiah(300000) not in html and "<s>" not in html


def test_halaman_isi_meneruskan_paket_aktif_dari_les_masa_atau_tagihan():
    import kelas_masa as km
    from orang_tua_kartu_les_baca import Les

    data = DataOrangTua("Raka", {"status": "belum_mulai"}, None, pesanan_pages.STATUS_SUDAH_DIBAYAR,
                        purna=KEADAAN_AKTIF, nominal_bayar=49000)
    les = Les("mini", "Mini Class", "online", 2, 8, "Senin & Rabu, 15.00", "Kelompok <X>", None)
    html_les = halaman.halaman_isi(data, False, tautan_paket=True, harga_kelas=HARGA, les=les).decode()
    # kartu les sudah memuat paket aktif: kartu Peta tidak mengulang "Kelas sedang diikuti" (mockup 3 Des)
    assert html_les.count('class="ortu-jalur-selesai"') == 0 and "Kelas sedang diikuti" not in html_les
    assert "Mini Class" in html_les and "Kelompok &lt;X&gt;" in html_les
    assert "Daftar kelas" not in html_les

    masa_aktif = (km.MasaPaket("private", "Private", "2026-12-30T17:00:00", 10, km.STATUS_AKTIF),)
    html_masa = halaman.halaman_isi(data, False, tautan_paket=True, harga_kelas=HARGA, masa_paket=masa_aktif).decode()
    assert html_masa.count('class="ortu-jalur-selesai"') == 3 and "Paket Private" in html_masa
    assert "Aktif sampai " in html_masa and "Daftar kelas" not in html_masa

    masa_habis = (km.MasaPaket("private", "Private", "2026-11-01T17:00:00", 0, km.STATUS_HABIS),)
    html_habis = halaman.halaman_isi(data, False, tautan_paket=True, harga_kelas=HARGA, masa_paket=masa_habis).decode()
    assert html_habis.count('class="ortu-jalur-selesai"') == 2 and f'href="{RUTE_RINGKASAN}?kode=private"' in html_habis

    tagihan_aktif = (km.KartuTagihan("mini", "Mini Class", 2, "aktif", "2026-12-02T10:00:00", 300_000, 300_123,
                                     mulai="2026-12-05T00:00:00"),)
    html_tagihan = halaman.halaman_isi(data, False, tautan_paket=True, harga_kelas=HARGA,
                                       tagihan_paket=tagihan_aktif).decode()
    assert html_tagihan.count('class="ortu-jalur-selesai"') == 3 and "Paket Mini Class" in html_tagihan
    assert "Aktif mulai " in html_tagihan and "Daftar kelas" not in html_tagihan



def test_kedaluwarsa_setelah_ditolak_lencana_koral_kalimat_dan_tombol_bayar_ulang():
    html = halaman._blok_pesanan(pesanan_pages.STATUS_KEDALUWARSA, True, ditolak_lewat=True)
    assert 'ceria-lencana-koral">Bukti ditolak<' in html
    assert pesanan_pages.COPY_STATUS_DITOLAK_LEWAT[1] in html
    assert "Bayar ulang · Rp49.000" in html and "Buka Peta Kemampuan" not in html
    biasa = halaman._blok_pesanan(pesanan_pages.STATUS_KEDALUWARSA, True)
    assert "ceria-lencana-kuning" in biasa and "Bukti ditolak" not in biasa


def test_lencana_ditolak_koral_lainnya_kuning():
    assert "ceria-lencana-koral" in halaman._blok_pesanan(pesanan_pages.STATUS_DITOLAK, True)
    for status in (pesanan_pages.STATUS_BELUM_BAYAR, pesanan_pages.STATUS_KEDALUWARSA):
        assert "ceria-lencana-kuning" in halaman._blok_pesanan(status, True), status


# --- F1 (3 Des 2026): langkah Kelas di jalur sebelum bayar mengikuti paket kelas aktif -------

PAKET_SINTETIS = {"nama": "Mini Class", "rincian": "3 dari 8 sesi selesai"}
JALUR_CEK = '<li class="ortu-jalur-selesai"><span aria-hidden="true">&#10003;</span>Cek gratis</li>'
JALUR_PETA_NANTI = '<li class="ortu-jalur-nanti"><span aria-hidden="true">2</span>Peta Kemampuan</li>'
JALUR_KELAS_SELESAI = ('<li class="ortu-jalur-selesai"><span aria-hidden="true">&#10003;</span>'
                       'Kelas private / Mini Class</li>')
JALUR_KELAS_NANTI = ('<li class="ortu-jalur-nanti"><span aria-hidden="true">3</span>'
                     'Kelas private / Mini Class</li>')
OL_JALUR = '<ol class="ortu-jalur-st" aria-label="Langkah">%s</ol>'
KALIMAT_POTONGAN_LANJUT = "Jadi potongan Rp49.000 saat lanjut kelas"


def test_sebelum_bayar_dengan_paket_aktif_mencentang_langkah_kelas_dan_peta_tetap_nomor_dua():
    # Arrange: Peta belum dibeli, paket kelas sudah aktif
    # Act
    html = halaman._blok_pesanan(pesanan_pages.STATUS_BELUM_BAYAR, True, paket_aktif=PAKET_SINTETIS)
    # Assert: Cek ✓, Peta bernomor 2, Kelas ✓
    assert OL_JALUR % (JALUR_CEK + JALUR_PETA_NANTI + JALUR_KELAS_SELESAI) in html


def test_paket_aktif_sebelum_bayar_menyembunyikan_butir_potongan_di_kedua_jalur():
    # Arrange + Act: jalur status butuh bayar, dan jalur cek selesai tanpa pesanan (form token)
    status_butuh_bayar = halaman._blok_pesanan(pesanan_pages.STATUS_KEDALUWARSA, True, paket_aktif=PAKET_SINTETIS)
    tanpa_pesanan = halaman._blok_pesanan(None, True, token_pesan="tok-sintetis", paket_aktif=PAKET_SINTETIS)
    # Assert
    for html in (status_butuh_bayar, tanpa_pesanan):
        assert KALIMAT_POTONGAN_LANJUT not in html
        assert OL_JALUR % (JALUR_CEK + JALUR_PETA_NANTI + JALUR_KELAS_SELESAI) in html
        assert "Buka Peta Kemampuan" in html


def test_tanpa_paket_aktif_sebelum_bayar_jalur_dan_butir_potongan_tetap_seperti_sebelumnya():
    html = halaman._blok_pesanan(pesanan_pages.STATUS_BELUM_BAYAR, True)
    assert OL_JALUR % (JALUR_CEK + JALUR_PETA_NANTI + JALUR_KELAS_NANTI) in html
    assert KALIMAT_POTONGAN_LANJUT in html


def test_status_tanpa_tindakan_tidak_berubah_oleh_paket_aktif():
    for status in STATUS_TANPA_BAYAR_LAGI:
        tanpa_paket = halaman._blok_pesanan(status, True)
        dengan_paket = halaman._blok_pesanan(status, True, paket_aktif=PAKET_SINTETIS)
        assert dengan_paket == tanpa_paket, status


# --- Kartu Belajar dengan guru: tiap opsi kelas menaut ke ringkasan (keputusan 8 Des 2026) ----------

NOMOR_WA = "https://wa.me/6200000000001"


def _kartu_belajar_dari(html: str) -> str:
    awal = html.index('id="ortu-belajar-guru"')
    return html[awal:html.index("</section>", awal)]


def test_kartu_belajar_guru_jalur_akun_setiap_opsi_menaut_ke_ringkasan_tanpa_tombol_daftar_kelas():
    kartu = _kartu_belajar_dari(_lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000))
    assert f'<a class="ortu-opsi-kelas-st ortu-opsi-tautan-st" href="{RUTE_RINGKASAN}?kode=private">' in kartu
    assert f'<a class="ortu-opsi-kelas-st ortu-opsi-tautan-st" href="{RUTE_RINGKASAN}?kode=mini">' in kartu
    assert kartu.count('class="ortu-opsi-panah-st"') == 2
    assert "Daftar kelas" not in kartu and f'href="{RUTE_PAKET}"' not in kartu and "<button" not in kartu


def test_kartu_belajar_guru_jalur_tautan_memuat_satu_tautan_admin_tanpa_rute_login():
    kartu = _kartu_belajar_dari(_lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000,
                                       baca_saja=True, nomor_wa=NOMOR_WA))
    assert RUTE_RINGKASAN not in kartu and RUTE_PAKET not in kartu
    assert kartu.count('<div class="ortu-opsi-kelas-st">') == 2 and "ortu-opsi-tautan-st" not in kartu
    assert kartu.count("<a ") == 1 and f'href="{NOMOR_WA}?text=' in kartu


def test_kartu_belajar_guru_jalur_tautan_tanpa_nomor_admin_hanya_kalimat_tanpa_tautan():
    kartu = _kartu_belajar_dari(_lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000, baca_saja=True))
    assert "<a " not in kartu and RUTE_RINGKASAN not in kartu
    assert kartu.count('<div class="ortu-opsi-kelas-st">') == 2


def test_kartu_belajar_guru_cabang_paket_aktif_tetap_tanpa_tautan_ringkasan():
    paket = {"nama": "Mini Class", "rincian": "3 dari 8 sesi selesai"}
    kartu = _kartu_belajar_dari(_lunas(tautan_paket=True, harga_kelas=HARGA, nominal_bayar=49000,
                                       nama_anak="Raka", paket_aktif=paket))
    assert "Paket aktif" in kartu and "Paket Mini Class" in kartu
    assert RUTE_RINGKASAN not in kartu and "ortu-opsi-tautan-st" not in kartu and "Daftar kelas" not in kartu

