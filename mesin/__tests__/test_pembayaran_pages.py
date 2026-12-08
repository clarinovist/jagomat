"""Susunan halaman Pembayaran bersama (`pembayaran_pages`) dan pemetaan Peta (`pesanan_pembayaran`): render murni, data sintetis."""
import re
from types import SimpleNamespace

import pytest

import sqlite3

import design_tokens as T
import pembayaran_pages as byr
import pembayaran_waktu
import pesanan_pembayaran
from pembayaran_style import GAYA_PEMBAYARAN
from pesanan_dasar import STATUS_BELUM_BAYAR, STATUS_DITOLAK, STATUS_KEDALUWARSA, STATUS_MENUNGGU_VERIFIKASI
from pesanan_permukaan import RUTE_MURID

REKENING = (("Bank", "Bank Contoh"), ("Nomor rekening", "1234 5678 90"), ("Atas nama", "PT Contoh Sintetis"))
BATAS = "2026-12-03T02:00:00"


def _teks(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def _data(**kw):
    dasar = dict(produk="Private", keterangan="Satu guru", untuk="Anak Sintetis", kelas="Kelas 4", kode_murid="JM-AAA-111",
                 rincian=(("Isi paket", "8 pertemuan"),), baris=(("Private, 8 pertemuan", 640000),
                                                                  ("Potongan Peta Kemampuan", -49000)),
                 info=("hijau", "Potongan terpasang."), nominal=591017, rekening=REKENING, batas=BATAS,
                 form_unggah=byr.FormAksi("/murid/paket/bukti?kode=private", "tok.b", "Unggah bukti"),
                 setelah_lunas=("Setelah lunas: atur jadwal", "Pilih hari dan jam."), tahap_akhir="Lunas, atur jadwal")
    dasar.update(kw)
    return byr.Pembayaran(**dasar)


def test_angka_sorot_tiga_digit_terakhir_tanpa_mengubah_nominal():
    assert byr.angka_sorot(591017) == 'Rp591.<span class="by-kode-unik">017</span>'
    assert _teks(byr.angka_sorot(39905)).replace(" ", "") == "Rp39.905"


def test_bayar_memuat_urutan_mockup_dan_total_dari_baris():
    html = byr.isi(_data())
    urutan = [html.index(x) for x in ("Untuk", "Isi paket", "Potongan Peta Kemampuan", "Potongan terpasang.",
                                       "Transfer ke", "Nominal persis", "Setelah lunas", "Unggah bukti")]
    assert urutan == sorted(urutan)
    teks = _teks(html)
    assert "−Rp49.000" in teks and "Total Rp591.000" in teks and byr.angka_sorot(591017) in html
    assert "Batas waktu 3 Des 2026, 09.00 WIB." in teks and "JM-AAA-111" in teks and "Kelas 4" in teks
    assert 'action="/murid/paket/bukti?kode=private"' in html and 'enctype="multipart/form-data"' in html
    assert 'class="by-tahap"' not in html


def test_rekening_kosong_tanpa_nominal_dan_tanpa_form():
    html = byr.isi(_data(rekening=()))
    assert byr.COPY_REKENING_KOSONG in html and "<form" not in html and "by-kode-unik" not in html
    assert "<form" not in byr.isi(_data(rekening=(), tahap=byr.TAHAP_PERIKSA))


def test_periksa_daftar_tahap_tiga_sekarang_dan_tanpa_janji_whatsapp():
    html = byr.isi(_data(tahap=byr.TAHAP_PERIKSA, form_unggah=None))
    assert html.count('aria-current="step"') == 1 and "(tahap sekarang)" in html and "Diperiksa tim" in html
    assert byr.COPY_MENUNGGU in _teks(html) and "WhatsApp" not in _teks(html) and "<form" not in html
    assert 'class="by-belum"' in html and "Lunas, atur jadwal" in html


def test_periksa_tanpa_form_unggah_dan_ada_tautan_orang_tua():
    html = byr.isi(_data(tahap=byr.TAHAP_PERIKSA))
    assert "<form" not in html and 'href="/murid/orang-tua"' in html and byr.COPY_TOMBOL_ORTU in html
    assert "Isi paket" not in html and "Setelah lunas" not in html


def test_tolak_alasan_ter_escape_lalu_cara_bayar_dan_unggah_ulang():
    html = byr.isi(_data(tahap=byr.TAHAP_TOLAK, alasan_tolak="<b>nominal beda</b>",
                         form_unggah=byr.FormAksi("/murid/paket/bukti?kode=private", "tok.b", "Unggah ulang bukti")))
    assert "&lt;b&gt;nominal beda&lt;/b&gt;" in html and "<b>nominal beda</b>" not in html
    assert "Bukti belum sesuai" in html and ">Unggah ulang bukti<" in html and "by-chip-koral" in html


def test_lunas_judul_sukses_semua_tahap_selesai_dan_satu_tombol():
    html = byr.isi(_data(tahap=byr.TAHAP_LUNAS, lunas=("Pembayaran lunas", "Pilih jadwal."),
                         tombol_lunas=("Lanjut", "/murid/paket")))
    assert "Pembayaran lunas" in html and 'aria-current="step"' not in html and html.count("(selesai)") == 4
    assert html.count('href="/murid/paket"') == 1 and "<form" not in html


def test_selesai_butuh_nada_status_dan_tanpa_cara_bayar():
    html = byr.isi(_data(tahap=byr.TAHAP_SELESAI, info=("koral", "Waktu habis."), label_selesai="Kedaluwarsa"))
    assert "Kedaluwarsa" in html and "Waktu habis." in html and "<form" not in html and "Nominal persis" not in html
    with pytest.raises(ValueError):
        _data(tahap=byr.TAHAP_SELESAI, info=("teal", "x"))


@pytest.mark.parametrize("href", ["https://contoh.test/x", "//contoh.test", "javascript:alert(1)"])
def test_tautan_luar_ditolak(href):
    with pytest.raises(ValueError):
        byr.isi(_data(tautan=(("x", href),)))
    with pytest.raises(ValueError):
        byr.isi(_data(form_unggah=byr.FormAksi(href, "t", "x")))


def test_nilai_dinamis_ter_escape_dan_tahap_tak_dikenal_ditolak():
    html = byr.isi(_data(untuk="<script>x</script>", produk="<i>p</i>", rincian=(("<a>", "<b>"),)))
    assert "<script>x" not in html and "<i>p</i>" not in html and "&lt;a&gt;" in html
    with pytest.raises(ValueError):
        _data(tahap="aneh")
    with pytest.raises(ValueError):
        _data(info=("ungu", "x"))


# --- pemetaan Peta (permukaan murid) --------------------------------------------------------------

def _tampil(status=STATUS_BELUM_BAYAR, nominal=49123, boleh_tagihan=False, boleh_unggah=True, jumlah=0, alasan=None):
    return SimpleNamespace(status=status, nominal=nominal, kedaluwarsa=BATAS, alasan_tolak=alasan, jumlah_bukti=jumlah,
                           boleh_tagihan=boleh_tagihan, boleh_unggah=boleh_unggah, boleh_ulang=False)


REK_PETA = SimpleNamespace(nama_bank="Bank Contoh", nomor_label="1234 5678 90", atas_nama="PT Contoh Sintetis")


def _token(aksi):
    return "tok." + aksi


def test_peta_belum_ada_tagihan_satu_tombol_tampilkan_rekening():
    data = pesanan_pembayaran.pembayaran(_tampil(nominal=None, boleh_tagihan=True, boleh_unggah=False), REK_PETA,
                                         _token, RUTE_MURID, "Anak Sintetis")
    html = byr.isi(data)
    assert html.count("<form") == 1 and 'action="/murid/pesanan/tagihan"' in html and 'value="tok.tagihan"' in html
    assert pesanan_pembayaran.COPY_TOMBOL_TAGIHAN in html and "Bank Contoh" not in html and "by-kode-unik" not in html
    assert "Total Rp49.000" in _teks(html)


def test_peta_tagihan_ada_nominal_dari_ledger_dan_unggah_ke_rute_murid():
    html = byr.isi(pesanan_pembayaran.pembayaran(_tampil(), REK_PETA, _token, RUTE_MURID, "Anak Sintetis"))
    assert byr.angka_sorot(49123) in html and 'action="/murid/pesanan/bukti"' in html and 'value="tok.bukti"' in html
    assert "QRIS" not in html and "Laporan Peta Kemampuan Anak Sintetis langsung terbit." in html


def test_peta_menunggu_dan_ditolak_dipetakan_status_lain_tidak():
    menunggu = pesanan_pembayaran.pembayaran(_tampil(STATUS_MENUNGGU_VERIFIKASI, boleh_unggah=False, jumlah=1),
                                             REK_PETA, _token, RUTE_MURID)
    assert menunggu.tahap == byr.TAHAP_PERIKSA and menunggu.form_unggah is None
    ditolak = pesanan_pembayaran.pembayaran(_tampil(STATUS_DITOLAK, alasan="buram", jumlah=1), REK_PETA, _token,
                                            RUTE_MURID)
    assert ditolak.tahap == byr.TAHAP_TOLAK and ditolak.form_unggah.teks == "Unggah ulang bukti"
    assert pesanan_pembayaran.pembayaran(_tampil(STATUS_KEDALUWARSA), REK_PETA, _token, RUTE_MURID) is None
    assert pesanan_pembayaran.pembayaran(_tampil(nominal=None, boleh_tagihan=False), REK_PETA, _token, RUTE_MURID) is None


def test_peta_lunas_satu_tombol_ke_laporan_di_halaman_orang_tua():
    html = byr.isi(pesanan_pembayaran.pembayaran_lunas("Anak Sintetis", "Kelas 4", "JM-AAA-111"))
    assert "Laporan Anak Sintetis sudah terbit" in html and html.count('href="/murid/orang-tua"') == 1
    assert "Buka laporan Peta Kemampuan" in html and "<form" not in html


@pytest.mark.parametrize("tahap", [byr.TAHAP_BAYAR, byr.TAHAP_TOLAK])
def test_form_unggah_satu_form_multipart_bayar_dan_ditolak(tahap):
    html = byr.isi(_data(tahap=tahap))
    m = re.search(r'<form\b[^>]*enctype="multipart/form-data"[^>]*>(.*?)</form>', html, re.S)
    assert m is not None
    isi_form = m.group(1)
    assert 'name="berkas"' in isi_form and 'name="token"' in isi_form and 'type="submit"' in isi_form
    assert "display:none" not in html


def test_halaman_bayar_tanpa_paragraf_refund():
    import pesanan_pages
    ident = SimpleNamespace(nama="Raka", kelas="Kelas 4", kode_murid="JM-AAA-111", order_id="ord_1",
                            role="murid", akun="akun-1")
    isi_peta = byr.isi(pesanan_pembayaran.pembayaran(_tampil(), REK_PETA, _token, RUTE_MURID, "Raka"))
    html_peta = pesanan_pages.halaman_pembayaran_murid(ident, isi_peta).decode()
    assert "funnel-catatan-st" not in html_peta and "Tidak ada uang kembali" not in html_peta
    assert html_peta.count("tidak dapat dikembalikan") == 1  # cukup satu kalimat pendek di kotak info
    assert "by-topbar" in html_peta and "Kembali ke halaman Ayah/Bunda" not in html_peta


def test_halaman_murid_non_bayar_memakai_topbar_bawaan_bukan_topbar_bayar():
    import pesanan_pages
    import pesanan_dasar as d
    from pesanan_permukaan import PERAN_MURID
    html = pesanan_pages.halaman_status(("akun-uji", PERAN_MURID), {
        "status": d.STATUS_BELUM_BAYAR, "nama_anak": "Raka", "qr": False, "aksi": None,
        "boleh_ulang": False, "belum_terperiksa": False,
    }, "tok").decode()
    assert "by-topbar" not in html and "Halaman Ayah/Bunda" in html
    assert "Bukti diunggah" not in html  # order lama bisa lunas lewat QRIS: tanpa daftar tahap transfer


def test_halaman_status_murid_memakai_catatan_refund_ringkas():
    import pesanan_pages
    import pesanan_dasar as d
    from pesanan_permukaan import PERAN_MURID
    html = pesanan_pages.halaman_status(("akun-uji", PERAN_MURID), {
        "status": d.STATUS_KEDALUWARSA, "nama_anak": "Raka", "qr": False, "aksi": None,
        "boleh_ulang": False, "belum_terperiksa": False,
    }, "tok").decode()
    assert pesanan_pages.COPY_REFUND_RINGKAS in html
    assert pesanan_pages.COPY_REFUND not in html and html.lower().count("tidak dapat dikembalikan") == 1


def test_daftar_tahap_memuat_jam_tagihan_bukti_dan_putusan():
    waktu = ("2026-11-30T02:00:00", "2026-11-30T02:12:00", "2026-11-30T04:40:00")
    periksa = _teks(byr.isi(_data(tahap=byr.TAHAP_PERIKSA, form_unggah=None, waktu=waktu)))
    assert "30 Nov, 09.00 WIB" in periksa and "30 Nov, 09.12 WIB" in periksa
    assert byr.COPY_BIASANYA in periksa
    tolak = _teks(byr.isi(_data(tahap=byr.TAHAP_TOLAK, waktu=waktu)))
    assert "Ditolak · 30 Nov, 11.40 WIB" in tolak
    lunas = _teks(byr.isi(_data(tahap=byr.TAHAP_LUNAS, waktu=waktu, lunas=("Lunas", ""))))
    assert "Disetujui · 30 Nov, 11.40 WIB" in lunas
    tanpa = _teks(byr.isi(_data(tahap=byr.TAHAP_PERIKSA, form_unggah=None)))
    assert " WIB" not in tanpa.split("Tagihan dibuat", 1)[1].split("Diperiksa tim", 1)[0]


def test_tanggal_jam_dan_jam_pendek_wib_memakai_bulan_singkat():
    assert byr.tanggal_jam_wib(BATAS) == "3 Des 2026, 09.00 WIB"
    assert byr.jam_pendek_wib("2026-11-30T02:12:00") == "30 Nov, 09.12 WIB"


def _blok_css(css, selektor):
    awal = css.index(selektor + " {")
    return css[awal:css.index("}", awal)]


def test_logo_bilah_bayar_menang_atas_gaya_shell_dan_ikon_maks_24px():
    blok = _blok_css(GAYA_PEMBAYARAN, ".murid-topbar-st.by-topbar .murid-brand-st")
    assert "font: 800 1rem/" in blok and "letter-spacing: normal" in blok and "gap: 6px" in blok
    assert "min-height: auto" in blok
    ikon = _blok_css(GAYA_PEMBAYARAN, ".murid-topbar-st.by-topbar .murid-brand-st img")
    assert "max-width: 24px" in ikon and "max-height: 24px" in ikon


def test_unggah_teks_bantuan_tidak_tebal_dan_judul_tetap_tebal():
    blok = _blok_css(GAYA_PEMBAYARAN, ".lg-isi .by-unggah > span:not(.by-unggah-nama)")
    assert "font-weight: 400" in blok and "font-size: inherit" in blok and f"color: {T.TEKS_VARIAN}" in blok
    assert "font-size: .8rem" in _blok_css(GAYA_PEMBAYARAN, ".by-unggah")


def test_peta_keterangan_lalu_memakai_nama_anak_atau_anak():
    html = _teks(byr.isi(pesanan_pembayaran.pembayaran(_tampil(), REK_PETA, _token, RUTE_MURID)))
    assert "Laporan Peta Kemampuan anak langsung terbit." in html
    assert "tidak dapat dikembalikan" in html


def test_pembaca_waktu_galat_atau_tanpa_baris_kosong():
    kon = sqlite3.connect(":memory:")
    assert pembayaran_waktu.kelas(kon, "kor_x") == pembayaran_waktu.KOSONG  # tabel tidak ada
    kon.execute("CREATE TABLE harian_tagihan(order_id TEXT, dibuat TEXT)")
    kon.execute("CREATE TABLE harian_bukti(order_id TEXT, diunggah TEXT)")
    kon.execute("CREATE TABLE harian_verifikasi(id INTEGER PRIMARY KEY, order_id TEXT, dibuat TEXT)")
    assert pembayaran_waktu.harian(kon, "hor_x") == pembayaran_waktu.KOSONG
    kon.execute("INSERT INTO harian_tagihan VALUES('hor_x','2026-11-30T02:00:00')")
    kon.execute("INSERT INTO harian_bukti VALUES('hor_x','2026-11-30T02:05:00'),('hor_x','2026-11-30T02:09:00')")
    assert pembayaran_waktu.harian(kon, "hor_x") == ("2026-11-30T02:00:00", "2026-11-30T02:09:00", "")


def test_skrip_nama_berkas_tanpa_atribut_supaya_ikut_hash_csp():
    # web.csp_tautan sengaja tidak meng-hash <script> beratribut; skrip beratribut akan diblokir CSP.
    assert byr.SKRIP_BERKAS.startswith("<script>(") and byr.SKRIP_BERKAS in byr.isi(_data())


def test_info_peta_tetap_menyebut_batas_90_hari():
    html = byr.isi(pesanan_pembayaran.pembayaran(_tampil(), REK_PETA, _token, RUTE_MURID, "Raka"))
    assert "Bukan langganan dan tidak dapat dikembalikan. Rp49.000 ini jadi potongan saat Ayah/Bunda mendaftarkan Raka ke kelas pertama dalam 90 hari." in _teks(html)


def test_info_peta_menyamarkan_nama_anak_yang_berisi_markup():
    # Arrange: nama sintetis dengan karakter markup; kalimat potongan harus tampil sebagai teks, bukan tag.
    nama = "Sin <b>Uji</b>"

    # Act
    html = byr.isi(pesanan_pembayaran.pembayaran(_tampil(), REK_PETA, _token, RUTE_MURID, nama))

    # Assert
    assert "mendaftarkan Sin &lt;b&gt;Uji&lt;/b&gt; ke kelas pertama dalam 90 hari." in html
    assert "Sin <b>Uji</b>" not in html


def test_periksa_kabar_lewat_aplikasi_dan_batas_1x24_jam():
    html = byr.isi(_data(tahap=byr.TAHAP_PERIKSA, form_unggah=None))
    teks = _teks(html)
    assert "kabarnya muncul di sini dan di halaman Ayah/Bunda" in teks and "Paling lambat 1×24 jam" in teks
    assert "WhatsApp" not in teks and "email" not in teks.lower()


def test_periksa_punya_tombol_cek_status_yang_memuat_ulang_halaman_ini_tanpa_form():
    # Arrange: bukti sudah diunggah, menunggu pemeriksaan tim
    data = _data(tahap=byr.TAHAP_PERIKSA, form_unggah=None)

    # Act
    html = byr.isi(data)

    # Assert: satu tautan GET ke dokumen ini (href kosong), di atas tombol ke halaman orang tua; tanpa POST ulang
    tombol = '<a class="ceria-tombol by-tombol" href="">Cek status pembayaran</a>'
    assert html.count(tombol) == 1
    assert html.index(tombol) < html.index("by-tombol-garis")
    assert "<form" not in html


def test_tombol_cek_status_hanya_saat_bukti_diperiksa():
    for tahap in (byr.TAHAP_BAYAR, byr.TAHAP_TOLAK, byr.TAHAP_LUNAS):
        assert byr.COPY_TOMBOL_CEK not in byr.isi(_data(tahap=tahap))


def test_halaman_bayar_di_laptop_satu_kolom_seukuran_hp_lewat_penanda_isi_pembayaran():
    import design_tokens as T
    import pembayaran_style
    aturan = (".murid-wadah-st:has(.%s), .murid-wadah-st:has(.lg-halaman-hp) { max-width: calc(%s + 2 * %s); }"
              % (byr.KELAS_PENANDA, T.BATAS_HP, T.ANAK_GUTTER))
    assert aturan in pembayaran_style.GAYA_PEMBAYARAN
    assert "by-topbar)" not in pembayaran_style.GAYA_PEMBAYARAN  # bilah atas dipakai halaman lain juga
    for tahap in (byr.TAHAP_BAYAR, byr.TAHAP_PERIKSA, byr.TAHAP_TOLAK):
        html = byr.isi(_data(tahap=tahap))
        assert html.startswith('<span class="%s" hidden></span>' % byr.KELAS_PENANDA)


# --- batas unggah (keputusan Pemilik 8 Des 2026, mockup Pembayaran layar 5) ---------------------------------------

def test_batas_unggah_tolak_tanpa_kotak_unggah_dan_tanpa_kalimat_bertentangan():
    html = byr.isi(_data(tahap=byr.TAHAP_TOLAK, form_unggah=None, batas_unggah=True, alasan_tolak="<b>kurang</b>"))
    teks = _teks(html)
    assert byr.COPY_BATAS_LABEL in teks and byr.COPY_BATAS_JUDUL in teks and byr.COPY_BATAS_HUBUNGI in teks
    assert "Dibantu tim" in teks and "Perlu unggah ulang" not in teks
    assert byr.COPY_DITOLAK not in teks and "<form" not in html and "by-kode-unik" not in html
    assert "Alasan penolakan terakhir: &lt;b&gt;kurang&lt;/b&gt;." in html and "<b>kurang</b>" not in html
    assert 'href="/murid/orang-tua"' in html


def test_tolak_biasa_tetap_memuat_unggah_ulang_dan_rekening():
    html = byr.isi(_data(tahap=byr.TAHAP_TOLAK, alasan_tolak="Nominal kurang"))
    assert byr.COPY_DITOLAK in _teks(html) and 'enctype="multipart/form-data"' in html and "by-kode-unik" in html
    assert byr.COPY_BATAS_JUDUL not in html


def test_peta_batas_bukti_tercapai_memakai_kartu_batas_unggah():
    tampil = _tampil(STATUS_DITOLAK, boleh_unggah=False, jumlah=pesanan_pembayaran.MAKS_BUKTI, alasan="Buram")
    data = pesanan_pembayaran.pembayaran(tampil, REK_PETA, _token, RUTE_MURID, "Raka")
    assert data.batas_unggah and data.catatan_bayar == "" and data.form_unggah is None
    teks = _teks(byr.isi(data))
    assert byr.COPY_BATAS_JUDUL in teks and "Alasan penolakan terakhir: Buram." in teks
    belum = pesanan_pembayaran.pembayaran(_tampil(STATUS_DITOLAK, jumlah=1), REK_PETA, _token, RUTE_MURID, "Raka")
    assert not belum.batas_unggah and belum.form_unggah is not None
