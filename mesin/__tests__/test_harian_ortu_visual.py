"""Kartu Latihan Harian di halaman orang tua (mockup V1/V2, 17 Des 2026): hari bercentang, cincin persen, keadaan kosong,
tombol ajakan "tanpa batas", dan sisi murid yang tidak berubah. Murni render, data sintetis, tanpa DB dan tanpa jaringan."""
import re

import pytest

import harian_langganan_dasar as dasar
import harian_langganan_pages as langganan_pages
import harian_langganan_ringkas as ringkas
import harian_latihan_store as hs
import harian_ortu_visual as V
import harian_pages
import orang_tua_data
import orang_tua_pages as P

TANGGAL = tuple("2027-01-%02d" % (4 + i) for i in range(7))  # 4 Jan 2027 = Senin, 7 hari bergulir
CEK = {"status": "selesai", "skor": 60, "kategori": "Perlu penguatan",
       "ringkasan": {"kuat": ["Penjumlahan"], "perlu": []}, "jumlah_soal": 15}
GRATIS = ringkas.Ringkasan("gratis", None, 0, None)
WA = "https://wa.me/6281234567890"


def _hari(*indeks):
    return tuple((t, i in indeks) for i, t in enumerate(TANGGAL))


def _kartu_dari_blok(ringk, ajakan="") -> str:
    return harian_pages.blok_orang_tua(ringk, None, ajakan)


def _kartu_halaman(harian, langganan, **kw) -> str:
    data = orang_tua_data.DataOrangTua("Anak", CEK, None, None, langganan, harian)
    html = P.halaman_isi(data, False, **kw).decode()
    kartu = html[html.index('id="ortu-harian"'):]
    return kartu[:kartu.index("</section>")]


def _teks(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


# --- deret hari -----------------------------------------------------------------------------------

@pytest.mark.parametrize("terisi", [(), (0,), (1, 5), (0, 1, 2, 3, 4, 5, 6)])
def test_deret_hari_jumlah_terisi_label_dan_hari_sen_min(terisi):
    html = V.deret_hari(terisi)

    assert html.count('class="ortu-hari-isi-st"') == len(terisi) and html.count("<svg") == len(terisi)
    assert 'role="img"' in html and 'aria-label="%d dari 7 hari berlatih"' % len(terisi) in html
    assert re.findall(r"</i>(\w+)</span>", html) == ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
    assert html.count('aria-hidden="true"') == len(terisi) and "#" not in re.sub(r"&#\d+;", "", html)


def test_deret_hari_menolak_indeks_di_luar_rentang():
    with pytest.raises(ValueError):
        V.deret_hari((7,))


def test_blok_menandai_hari_sesuai_nama_hari_data_bukan_urutan():
    # 4 Jan 2027 = Senin; indeks data 0 dan 6 = Senin dan Minggu -> kolom Sen dan Min terisi.
    html = _kartu_dari_blok(hs.RingkasanHarian("t4", _hari(0, 6), 10, 5))

    isi = re.findall(r'class="ortu-hari-isi-st"><i>.*?</i>(\w+)</span>', html)
    assert isi == ["Sen", "Min"] and 'aria-label="2 dari 7 hari berlatih"' in html
    assert "7 hari terakhir" in html and "hari ini" not in html.lower()


# --- kepala dan chip ------------------------------------------------------------------------------

def test_kepala_memakai_chip_tingkat_terakhir_dan_menggantikan_kalimat_lama():
    html = _kartu_dari_blok(hs.RingkasanHarian("t4", _hari(1), 10, 5))

    assert '<div class="ortu-kepala-k-st"><h2>Latihan Harian</h2><span class="ortu-chip-st">Kelas 4</span></div>' in html
    assert "Terakhir berlatih" not in html and "ceria-titik" not in html and "ortu-ubin-st" not in html


def test_chip_hilang_bila_tingkat_kosong_tetapi_sudah_ada_soal():
    html = _kartu_dari_blok(hs.RingkasanHarian(None, _hari(1), 4, 2))

    assert '<div class="ortu-kepala-k-st"><h2>Latihan Harian</h2></div>' in html and "ortu-chip-st" not in html
    assert "ortu-cincin-st" in html


def test_kepala_meng_escape_judul_dan_chip():
    html = V.kepala("<b>J</b>", "<i>c</i>")

    assert "<b>J</b>" not in html and "&lt;b&gt;J&lt;/b&gt;" in html and "<i>c</i>" not in html and "&lt;i&gt;c&lt;/i&gt;" in html


# --- cincin persen --------------------------------------------------------------------------------

@pytest.mark.parametrize("persen,teks", [(0, "0%"), (78, "78%"), (100, "100%")])
def test_cincin_persen_label_teks_dan_busur(persen, teks):
    html = V.cincin_persen(persen, teks)

    assert 'aria-label="%d%% tepat"' % persen in html and ">%s</text>" % teks in html
    assert 'class="ortu-cincin-jalur"' in html
    assert html.count('class="ortu-cincin-busur"') == (1 if persen else 0)  # 0%: tanpa busur agar tidak jadi titik


def test_cincin_persen_panjang_busur_sebanding_dengan_persen():
    sepuluh = float(re.search(r'stroke-dasharray="([\d.]+) ([\d.]+)"', V.cincin_persen(10, "10%")).group(1))
    penuh = re.search(r'stroke-dasharray="([\d.]+) ([\d.]+)"', V.cincin_persen(100, "100%"))

    assert float(penuh.group(1)) == float(penuh.group(2)) and abs(float(penuh.group(1)) / sepuluh - 10) < 0.1


def test_cincin_persen_none_tanpa_busur_dengan_tanda_pisah_yang_sama():
    ringk = hs.RingkasanHarian("t4", _hari(), 0, 0)
    html = _kartu_dari_blok(ringk)

    assert ringk.persen_benar is None and harian_pages.teks_persen_tepat(ringk) == "-"
    assert "ortu-cincin-busur" not in html and ">-</text>" in html and 'aria-label="belum ada persen tepat"' in html


def test_cincin_persen_menolak_persen_di_luar_rentang():
    with pytest.raises(ValueError):
        V.cincin_persen(101, "101%")


def test_dua_angka_besar_dari_ringkasan_tanpa_ubin_lama():
    html = _kartu_dari_blok(hs.RingkasanHarian("t4", _hari(0, 2, 4), 12, 9))

    assert "<b>3</b><span>hari latihan</span>" in html and "<b>12</b><span>soal dikerjakan</span>" in html
    assert 'aria-label="75% tepat"' in html and "<b>3/7</b>" not in html and "<li>" not in html


# --- keadaan kosong -------------------------------------------------------------------------------

def test_keadaan_kosong_tujuh_titik_kosong_satu_baris_tanpa_cincin_dan_angka():
    html = _kartu_dari_blok(hs.RingkasanHarian(None, _hari(), 0, 0))

    assert 'aria-label="0 dari 7 hari berlatih"' in html and "ortu-hari-isi-st" not in html and "<svg" not in html
    assert "Belum berlatih 7 hari terakhir" in html and "Belum ada Latihan Harian" not in html
    assert "ortu-cincin" not in html and "ortu-angka-st" not in html and "ortu-chip-st" not in html


# --- tombol ajakan --------------------------------------------------------------------------------

def test_tombol_ajakan_teks_href_dan_kelas_tombol_utama():
    html = langganan_pages.tombol_tanpa_batas()

    assert html == ('<a class="ortu-tombol-st ortu-lebar-st" href="/pembayaran?produk=langganan">'
                    "Latihan tanpa batas · Rp39.000/bulan</a>")


def test_tombol_ajakan_harga_dari_sumber_dan_di_escape(monkeypatch):
    monkeypatch.setattr(langganan_pages, "teks_harga_ortu", lambda: "Rp45.000/bulan")
    assert "Latihan tanpa batas · Rp45.000/bulan</a>" in langganan_pages.tombol_tanpa_batas()

    monkeypatch.setattr(langganan_pages, "teks_harga_ortu", lambda: "<b>1</b>")
    html = langganan_pages.tombol_tanpa_batas()
    assert "<b>1</b>" not in html and "&lt;b&gt;1&lt;/b&gt;" in html


def test_tombol_ajakan_jalur_tautan_wa_admin_atau_kalimat():
    wa = langganan_pages.tombol_tanpa_batas(baca_saja=True, nomor_wa=WA)
    polos = langganan_pages.tombol_tanpa_batas(baca_saja=True)

    assert 'href="%s?text=' % WA in wa and "/pembayaran" not in wa and 'rel="noopener noreferrer"' in wa
    assert "<a " not in polos and "ortu-kecil-st" in polos


def test_halaman_belum_berlangganan_satu_tombol_ajakan_tanpa_kalimat_lama():
    kartu = _kartu_halaman(hs.RingkasanHarian("t4", _hari(1), 10, 5), GRATIS)

    assert kartu.count("ortu-tombol-st") == 1 and kartu.count('href="/pembayaran?produk=langganan"') == 1
    assert "Latihan tanpa batas · Rp39.000/bulan" in kartu
    teks = _teks(kartu)
    assert "Anak tetap bisa 1 sesi" not in teks and "Dapatkan latihan tanpa batas" not in teks and "Buka latihan" not in teks


def test_halaman_kosong_belum_berlangganan_chip_gratis_dan_tombol():
    kartu = _kartu_halaman(hs.RingkasanHarian(None, _hari(), 0, 0), GRATIS)

    assert 'class="ortu-chip-st ortu-chip-hijau-st">Gratis 1 sesi per hari</span>' in kartu
    assert "Belum berlatih 7 hari terakhir" in kartu and "Latihan tanpa batas · Rp39.000/bulan" in kartu


def test_halaman_kosong_jalur_tautan_tanpa_rute_berlogin():
    kartu = _kartu_halaman(hs.RingkasanHarian(None, _hari(), 0, 0), GRATIS, baca_saja=True, nomor_wa=WA)

    assert 'href="%s?text=' % WA in kartu and "/pembayaran" not in kartu and "Gratis 1 sesi per hari" in kartu


LAIN = {
    "aktif": ringkas.Ringkasan("langganan", "2026-12-23T03:00:00", 22, None),
    "segera": ringkas.Ringkasan("langganan", "2026-12-23T03:00:00", 2, None),
    "belum_bayar": ringkas.Ringkasan("gratis", None, 0, dasar.STATUS_BELUM_BAYAR, None, "Bulanan"),
    "menunggu": ringkas.Ringkasan("gratis", None, 0, dasar.STATUS_MENUNGGU, None, "Bulanan"),
    "ditolak": ringkas.Ringkasan("gratis", None, 0, dasar.STATUS_DITOLAK, "Nominal kurang", "Bulanan"),
    "les": ringkas.Ringkasan("les", None, 0, None),
    "paket": ringkas.Ringkasan("paket", None, 0, None),
}


@pytest.mark.parametrize("nama", sorted(LAIN))
@pytest.mark.parametrize("pernah", [True, False])
def test_keadaan_lain_tanpa_tombol_ajakan_dan_tanpa_chip_gratis(nama, pernah):
    ringk = hs.RingkasanHarian("t4", _hari(1), 10, 5) if pernah else hs.RingkasanHarian(None, _hari(), 0, 0)
    data = orang_tua_data.DataOrangTua("Anak", CEK, None, None, LAIN[nama], ringk)
    html = P.halaman_isi(data, False).decode()
    kartu = html[html.index('id="ortu-harian"'):]
    kartu = kartu[:kartu.index("</section>")]

    assert "Latihan tanpa batas ·" not in html and "Gratis 1 sesi per hari" not in kartu
    assert 'href="/pembayaran?produk=langganan"' not in kartu and "ortu-tombol-st" not in kartu


def test_ajakan_tanpa_batas_dan_kartu_langganan_belum_tidak_berubah():
    ajakan = langganan_pages.ajakan_tanpa_batas()
    kartu = langganan_pages.kartu_orang_tua(GRATIS)

    assert "Anak tetap bisa 1 sesi Latihan Harian gratis setiap hari." in ajakan
    assert ">Dapatkan latihan tanpa batas</a>" in ajakan and "Rp39.000/bulan" in ajakan and "ortu-tombol-st" not in ajakan
    assert 'class="ortu-langgan-aksi-st"' in kartu and "ortu-tombol-st" not in kartu


# --- sisi murid tidak berubah ---------------------------------------------------------------------

def test_beranda_murid_titik_hari_tidak_berubah():
    pekan = tuple((t, i == 4) for i, t in enumerate(TANGGAL))
    html = harian_pages.kartu_beranda(None, None, False, pekan)
    kosong = '<li class="ceria-kosong"><i></i>%s<span class="ceria-sr">, belum berlatih</span></li>'
    isi = '<li class="ceria-isi"><i></i>Jum<span class="ceria-sr">, berlatih</span></li>'

    assert '<ul class="ceria-titik ceria-krem">' in html and isi in html
    assert kosong % "Sen" in html and kosong % "Min" in html
    assert "ortu-hari" not in html and "ortu-cincin" not in html and "<svg" not in html


def test_titik_hari_bersama_tidak_berubah():
    import playful_components as C

    html = C.titik_hari({0}, latar="krem")

    assert html.startswith('<ul class="ceria-titik ceria-krem"><li class="ceria-isi"><i></i>Sen')
    assert html.count("<li") == 7 and "<svg" not in html
