"""Halaman /murid/langganan gaya ceria (F3): pilih paket, tagihan, status (murni render, data sintetis)."""
import re
from types import MappingProxyType, SimpleNamespace

import pytest

import harian_langganan_dasar as dasar
import harian_langganan_pages as halaman
import harian_langganan_ringkas as ringkas
import pembayaran_pages as byr
import pesanan_murid_pages

BERAKHIR = "2026-12-23T03:00:00"
REKENING = SimpleNamespace(nama_bank="Bank Contoh", nomor_label="1234 5678 90", atas_nama="PT Contoh Sintetis")


def _token(aksi):
    return "tok." + aksi


def _tampil(status=dasar.STATUS_BELUM_BAYAR, paket="bulanan", alasan=None, jumlah_bukti=0, boleh=True):
    return SimpleNamespace(paket=dasar.PAKET[paket], nominal=dasar.PAKET[paket].rupiah + 427, status=status,
                           kedaluwarsa="2026-11-25T03:00:00", alasan_tolak=alasan, jumlah_bukti=jumlah_bukti,
                           boleh_unggah=boleh)


def _gratis():
    return ringkas.Ringkasan("gratis", None, 0, None)


def _aktif(tagihan=None):
    return ringkas.Ringkasan("langganan", BERAKHIR, 20, tagihan)


def _halaman(r, tampil=None, rekening=REKENING) -> str:
    """Hanya `<body>`: CSS di `<head>` memuat nama kelas dan kata yang bukan teks tampil."""
    return halaman.halaman_langganan(r, tampil, rekening, _token).decode().split("</head>", 1)[1]


def _teks(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def _maskot(html: str) -> int:
    return html.count('class="ceria-maskot"')


# --- pilih paket -------------------------------------------------------------------------------

def test_pilih_paket_dua_form_native_dengan_teks_tombol_lama():
    html = _halaman(_gratis())
    assert html.count('action="/murid/langganan/buat"') == 2 and html.count("<form") == 2
    assert "Pilih Bulanan Rp39.000" in html and "Pilih Tahunan Rp299.000" in html
    assert 'value="tok.harian_buat:bulanan"' in html and 'value="tok.harian_buat:tahunan"' in html
    assert html.count('<button type="submit"') == 2 and "Pilih yang cocok ya, Ayah/Bunda!" in html


def test_pilih_paket_tahunan_paling_hemat_dihitung_dari_paket():
    teks = _teks(_halaman(_gratis()))
    assert "Paling hemat" in teks and "Setara sekitar Rp25.000/bulan" in teks and "Hemat Rp169.000" in teks
    assert teks.count("Paling hemat") == 1 and teks.count("Hemat Rp") == 1


def test_hemat_dan_setara_bukan_angka_tulis_tangan(monkeypatch):
    paket = MappingProxyType({
        "bulanan": dasar.Paket("bulanan", "Bulanan", 50000, 1),
        "tahunan": dasar.Paket("tahunan", "Tahunan", 480000, 12),
    })
    monkeypatch.setattr(dasar, "paket_berlaku", lambda kon=None: paket)
    teks = _teks(_halaman(_gratis()))
    assert "Hemat Rp120.000" in teks and "Setara sekitar Rp40.000/bulan" in teks
    assert "Rp169.000" not in teks and "Rp25.000" not in teks
    assert "Pilih Tahunan Rp480.000" in teks


@pytest.mark.parametrize("harga_tahunan", [600000, 650000])
def test_tanpa_hemat_stiker_dan_angka_hemat_disembunyikan(monkeypatch, harga_tahunan):
    katalog = MappingProxyType({
        "bulanan": dasar.Paket("bulanan", "Bulanan", 50000, 1),
        "tahunan": dasar.Paket("tahunan", "Tahunan", harga_tahunan, 12)})
    monkeypatch.setattr(dasar, "paket_berlaku", lambda kon=None: katalog)
    teks = _teks(_halaman(_gratis()))
    assert "Paling hemat" not in teks and "Hemat Rp" not in teks and "Setara sekitar" not in teks


def test_hitung_hemat_membulatkan_setara_ke_ribuan():
    tahunan = dasar.PAKET["tahunan"]
    assert halaman.hitung_hemat(tahunan) == (25000, 169000)
    assert halaman.hitung_hemat(dasar.PAKET["bulanan"]) is None


def test_perpanjang_mengganti_teks_tombol_dan_hanya_satu_maskot():
    html = _halaman(_aktif())
    assert "Perpanjang Bulanan Rp39.000" in html and "Perpanjang Tahunan Rp299.000" in html
    assert "Pilih Bulanan" not in html and _maskot(html) == 1  # hero aktif; "menunjuk" tidak ikut


def _aktif_sisa(sisa: int):
    return ringkas.Ringkasan("langganan", BERAKHIR, sisa, None)


def test_aktif_sisa_lebih_dari_tujuh_hari_pilihan_perpanjang_dilipat_tanpa_open():
    html = _halaman(_aktif_sisa(20))
    assert '<details class="lg-lain"><summary>Perpanjang lebih awal</summary>' in html
    lipat = html.split('<details class="lg-lain">')[1].split("</details>")[0]
    assert "Perpanjang Bulanan Rp39.000" in lipat and "Perpanjang Tahunan Rp299.000" in lipat
    assert html.count('action="/murid/langganan/buat"') == 2


@pytest.mark.parametrize("sisa", [1, 3, 7])
def test_aktif_sisa_tujuh_hari_atau_kurang_pilihan_perpanjang_terbuka(sisa):
    html = _halaman(_aktif_sisa(sisa))
    assert '<details class="lg-lain" open><summary>Perpanjang lebih awal</summary>' in html


def test_aktif_sisa_delapan_hari_pilihan_perpanjang_masih_dilipat():
    html = _halaman(_aktif_sisa(8))
    assert '<details class="lg-lain"><summary>Perpanjang lebih awal</summary>' in html


def test_tidak_aktif_tanpa_lipatan_dan_pilih_paket_seperti_dulu():
    html = _halaman(_gratis())
    assert "<details" not in html and "Pilih Bulanan Rp39.000" in html


# --- tagihan: susunan Pembayaran bersama (mockup 30 Nov 2026) -------------------------------------

def test_tagihan_memakai_susunan_pembayaran_bersama_dengan_nominal_sorot():
    html = _halaman(_gratis(), _tampil())
    assert '<p class="lg-nominal"><strong>' + byr.angka_sorot(39427) + "</strong></p>" in html
    assert byr.COPY_PERSIS in html and ">Pembayaran</h1>" in html and "Latihan Harian, 1 bulan" in _teks(html)
    assert 'class="by-tahap"' not in html and "Pilih Bulanan" not in html
    assert "Bank Contoh" in html and "1234 5678 90" in html and "PT Contoh Sintetis" in html
    assert "Batas waktu 25 Nov 2026, 10.00 WIB." in _teks(html) and "lg-kertas" in html


def test_tagihan_form_unggah_tetap_fungsional():
    html = _halaman(_gratis(), _tampil())
    assert 'action="/murid/langganan/bukti"' in html and 'enctype="multipart/form-data"' in html
    assert 'name="berkas" accept="image/jpeg,image/png,application/pdf" required' in html
    assert 'name="token" value="tok.harian_bukti"' in html and ">Unggah bukti<" in html and _maskot(html) == 0


def test_tagihan_tanpa_rekening_tidak_menampilkan_form_dan_tidak_mengarang_rincian():
    html = _halaman(_gratis(), _tampil(), rekening=None)
    assert "Rekening tujuan belum tersedia" in html and "<form" not in html and "lg-nominal" not in html
    assert "by-kode-unik" not in html


def test_tahap_mengikuti_status_tagihan():
    belum = _halaman(_gratis(), _tampil())
    assert 'aria-current="step"' not in belum
    for status, teks in ((dasar.STATUS_DITOLAK, "Bukti belum sesuai"), (dasar.STATUS_MENUNGGU, "Diperiksa tim")):
        html = _halaman(_gratis(), _tampil(status, jumlah_bukti=1))
        sekarang = re.search(r'<li aria-current="step"><span class="by-bulat" aria-hidden="true">(\d)</span><span>([^<]+)',
                             html)
        assert sekarang.groups() == ("3", teks) and "(tahap sekarang)" in html


def test_tahunan_menyebut_hemat_dari_paket():
    teks = _teks(_halaman(_gratis(), _tampil(paket="tahunan")))
    assert "Hemat Rp169.000 dibanding 12 × Rp39.000." in teks and "Latihan Harian, 12 bulan" in teks


# --- status ------------------------------------------------------------------------------------

def test_menunggu_kartu_kuning_tanpa_maskot_dan_tanpa_janji_whatsapp():
    html = _halaman(_gratis(), _tampil(dasar.STATUS_MENUNGGU, jumlah_bukti=1))
    assert "by-chip-biru" in html and ">Bukti diperiksa<" in html and "Bukti sudah kami terima" in html
    assert _maskot(html) == 0 and html.count("Bukti sudah kami terima") == 1 and "WhatsApp" not in _teks(html)
    assert "<form" not in html and 'href="/murid/orang-tua"' in html


def test_ditolak_menampilkan_alasan_ter_escape_dan_unggah_ulang():
    html = _halaman(_gratis(), _tampil(dasar.STATUS_DITOLAK, alasan="<i>kurang</i>", jumlah_bukti=1))
    assert "&lt;i&gt;kurang&lt;/i&gt;" in html and "<i>kurang</i>" not in html
    assert "by-chip-koral" in html and ">Unggah ulang bukti<" in html and _maskot(html) == 0


def test_aktif_tanpa_tagihan_hero_dengan_maskot_merayakan_dan_konfeti():
    html = _halaman(_aktif())
    assert "ceria-hero" in html and "ceria-konfeti" in html and "maskot-merayakan" in html and _maskot(html) == 1
    assert "Latihan Harian tanpa batas aktif sampai 23 Des 2026." in _teks(html)


def test_perpanjang_dengan_tagihan_terbuka_menjadi_halaman_pembayaran():
    html = _halaman(_aktif(), _tampil())
    assert "ceria-hero" not in html and _maskot(html) == 0 and "Pilih Bulanan" not in html
    assert halaman.COPY_PENGANTAR_PERPANJANG in html and ">Pembayaran</h1>" in html


def test_setelah_lunas_perpanjang_bulanan_menawarkan_tahunan():
    html = _halaman(_aktif(), _tampil())
    assert "Ganti ke tahunan · Rp299.000" in _teks(html)
    assert 'href="/murid/langganan#paket-tahunan"' in html
    assert "Perpanjang 1 bulan" not in _teks(html)  # paket yang sedang dibayar tidak ditawarkan lagi


def test_setelah_lunas_perpanjang_tahunan_menawarkan_bulanan():
    html = _halaman(_aktif(), _tampil(paket="tahunan"))
    assert "Perpanjang 1 bulan · Rp39.000" in _teks(html)
    assert 'href="/murid/langganan#paket-bulanan"' in html
    assert "Ganti ke tahunan" not in _teks(html)


def test_pembayaran_langganan_baru_tanpa_tautan_perpanjang():
    html = _halaman(_gratis(), _tampil())
    assert "Perpanjang 1 bulan" not in _teks(html) and "Ganti ke tahunan" not in _teks(html)


def test_menunggu_saat_aktif_tanpa_maskot_dan_menyebut_tanggal():
    html = _halaman(_aktif(), _tampil(dasar.STATUS_MENUNGGU, jumlah_bukti=1))
    assert _maskot(html) == 0 and "ceria-hero" not in html and ">Bukti diperiksa<" in html
    assert "Ke halaman orang tua" in html and "<form" not in html


def test_perpanjang_tahunan_tetap_menyebut_tanggal_berakhir():
    teks = _teks(_halaman(_aktif(), _tampil(paket="tahunan")))
    assert "Aktif sekarang sampai 23 Des 2026" in teks and "Hemat Rp169.000" in teks
    assert "Aktif sekarang sampai" not in _teks(_halaman(_gratis(), _tampil()))


def test_murid_les_kartu_hijau_dan_pilih_paket_tetap_satu_maskot():
    html = _halaman(ringkas.Ringkasan("les", None, 0, None))
    assert "ceria-status-hijau" in html and "Dari les" in html and _maskot(html) == 1


def test_paket_belum_dibuka_tanpa_form():
    html = _halaman(_gratis(), rekening=None)
    assert "Pembayaran langganan belum dibuka" in html and "<form" not in html and _maskot(html) == 0


@pytest.mark.parametrize("r,tampil", [(_gratis(), None), (_gratis(), _tampil()), (_aktif(), None),
                                      (_gratis(), _tampil(dasar.STATUS_MENUNGGU))])
def test_semua_keadaan_tanpa_skrip_dan_tanpa_data_terlarang(r, tampil):
    html = _halaman(r, tampil)
    tanpa_unggah = html.replace(byr.SKRIP_BERKAS, '')
    assert "<script" not in tanpa_unggah and html.count('id="judul-langganan"') == 1
    for terlarang in ("wa.me", "tel:", "hor_", "diagnos", "malrule"):
        assert terlarang not in html.lower()


def test_halaman_info_tetap_punya_tautan_kembali_dan_tanpa_form():
    html = halaman.halaman_info("Judul <b>", "Isi & teks").decode()
    assert "Judul &lt;b&gt;" in html and "Isi &amp; teks" in html and 'href="/murid/langganan"' in html
    assert "<form" not in html


# --- pembungkus bersama dengan halaman Peta pesanan --------------------------------------------

def test_halaman_murid_tanpa_css_tambahan_identik_dengan_bentuk_lama():
    badan = '<h1 id="j">X</h1><p>isi</p>'
    polos = pesanan_murid_pages.halaman_murid("Judul", "j", badan, "/murid", "Beranda")
    assert polos == pesanan_murid_pages.halaman_murid("Judul", "j", badan, "/murid", "Beranda", css_tambahan="")
    assert b"ceria-" not in polos and b"lg-kartu" not in polos


def test_css_tambahan_hanya_menambah_css_setelah_gaya_akun():
    badan = '<h1 id="j">X</h1>'
    polos = pesanan_murid_pages.halaman_murid("J", "j", badan, "/murid", "Beranda").decode()
    tambah = pesanan_murid_pages.halaman_murid("J", "j", badan, "/murid", "Beranda", css_tambahan=".zzz{}").decode()
    assert tambah.replace(".zzz{}", "", 1) == polos and tambah.count(".zzz{}") == 1


def test_halaman_murid_bawaan_sama_dengan_rakitan_lama_tanpa_parameter():
    """Halaman Peta pesanan (pemanggil lain) tidak berubah: <head> = gaya_stitch + GAYA_AKUN, tanpa tambahan."""
    import brand
    from account_style import GAYA_AKUN
    from murid_shell import PANAH_KEMBALI, aksi_topbar, bungkus_murid, kepala_murid, topbar_murid
    from style_stitch import gaya_stitch
    badan = '<h1 id="j">X</h1><p>isi</p>'
    topbar = topbar_murid(aksi_topbar("/murid", "Beranda", PANAH_KEMBALI))
    utama = (f'<main class="{pesanan_murid_pages.KELAS_UTAMA}" aria-labelledby="j">{badan}</main>')
    lama = f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{brand.judul("Judul")}</title>
{brand.tag_kepala()}{kepala_murid(gaya_stitch() + GAYA_AKUN)}</head>
<body class="st">{bungkus_murid(topbar + utama)}</body></html>""".encode()
    assert pesanan_murid_pages.halaman_murid("Judul", "j", badan, "/murid", "Beranda") == lama


def test_nilai_berkutip_ter_escape_di_atribut_dan_teks():
    html = halaman.halaman_langganan(_gratis(), None, REKENING, lambda aksi: '" onfocus="x').decode()
    assert '" onfocus' not in html and 'value="&quot; onfocus=&quot;x"' in html
    tolak = _halaman(_gratis(), _tampil(dasar.STATUS_DITOLAK, alasan='" onclick="y'))
    assert "&quot; onclick=&quot;y" in tolak and '" onclick' not in tolak


def test_modul_tak_lagi_memakai_escape_tanpa_kutip_dari_cek_pages():
    from pathlib import Path
    sumber = Path(halaman.__file__).read_text()
    assert "cek_pages" not in sumber
    assert halaman._e('a"b') == "a&quot;b"


# --- tautan masuk Paket Belajar (hanya bila sakelar PAKET_BELAJAR aktif; pemanggil memutuskan) -------

def test_tautan_paket_belajar_hanya_bila_diminta():
    bawaan = halaman.halaman_langganan(_gratis(), None, REKENING, _token)
    dengan = halaman.halaman_langganan(_gratis(), None, REKENING, _token, tautan_paket=True).decode()
    assert b'href="/murid/paket"' not in bawaan
    assert 'href="/murid/paket"' in dengan and dengan.count('href="/murid/paket"') == 1
    assert "Belajar bersama Guru" in _teks(dengan)
    assert halaman.halaman_langganan(_gratis(), None, REKENING, _token, tautan_paket=False) == bawaan


# --- teks dan perpanjangan ikut mockup Pembayaran (keputusan Pemilik 8 Des 2026) ------------------------------------

def test_teks_langganan_baru_ikut_mockup():
    html = _halaman(_gratis(), _tampil())
    teks = _teks(html)
    assert "Berhenti kapan saja" in teks and "Tingkat 1–6, Tantangan OSN, lencana" in teks
    assert "Aktif 1 bulan sejak disetujui" in teks and "Latihan Harian · Bulanan" in teks
    assert "Paket Bulanan" not in teks and "Setelah diperpanjang" not in teks
    tahunan = _teks(_halaman(_gratis(), _tampil(paket="tahunan")))
    assert "Bayar sekali untuk 12 bulan" in tahunan and "12 bulan sejak disetujui" in tahunan


def test_perpanjangan_menyebut_tanggal_setelah_diperpanjang_dan_tidak_terputus():
    html = halaman.halaman_langganan(_aktif(), _tampil(), REKENING, _token,
                                     berakhir_baru="2027-01-23T03:00:00").decode().split("</head>", 1)[1]
    teks = _teks(html)
    assert "Perpanjangan · berhenti kapan saja" in teks
    assert "Aktif sekarang sampai 23 Des 2026" in teks and "Setelah diperpanjang 23 Jan 2027" in teks
    assert "Setelah lunas: langsung lanjut" in teks and "Latihan Harian anak tidak terputus." in teks
    assert "Aktif 1 bulan sejak disetujui" not in teks


def test_langganan_batas_unggah_kartu_tim_membantu_tanpa_form():
    html = _halaman(_gratis(), _tampil(dasar.STATUS_DITOLAK, alasan="Buram", jumlah_bukti=dasar.MAKS_BUKTI, boleh=False))
    teks = _teks(html)
    assert byr.COPY_BATAS_JUDUL in teks and "Alasan penolakan terakhir: Buram." in teks and "WhatsApp" in teks
    assert "<form" not in html and byr.COPY_DITOLAK not in teks and halaman.COPY_BATAS_BUKTI not in teks
