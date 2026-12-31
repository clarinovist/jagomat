"""Markup `/tka`: urutan halaman depan, tautan, harga Mini Class, janji data, soal kuis, CSP, dan `?dari=`."""
from __future__ import annotations

import ast
import base64
import hashlib
import operator
import html
import re
import urllib.parse
from fractions import Fraction

import pytest

import brand
import pantauan_asal
import tka_data_1
import tka_data_2
import tka_data_3
import tka_kuis
import tka_landing_pages as L
import web
from tka_landing_browser import SKRIP_TKA

HARGA = {"mini": 300_000, "private": 640_000}
_OPERATOR = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _halaman(harga=HARGA) -> str:
    return L.halaman(None, harga).decode("utf-8")


def _badan(isi: str) -> str:
    """Markup tanpa stylesheet dan skrip: hanya yang dibaca pengunjung."""
    badan = isi.split("<body", 1)[1]
    return re.sub(r"<script\b[^>]*>.*?</script>", "", badan, flags=re.S)


def _depan(isi: str) -> str:
    return _badan(isi).split('id="tka-depan"', 1)[1].split('id="tka-kuis"', 1)[0]


def _butir_tanya(isi: str, tanya: str) -> str:
    return _badan(isi).split(f"<summary>{tanya}</summary>", 1)[1].split("</details>", 1)[0]


def test_tautan_tryout_berupa_href_statis():
    tombol = re.findall(r"<a [^>]*data-tka-tryout[^>]*>", _halaman())
    assert len(tombol) == 2  # tautan tanpa JS di halaman depan, dan hasil 5 soal
    assert all('href="/tka/tryout/1"' in t for t in tombol)


def test_daftar_tombol_utama_dan_soal_kuis_tidak_tampil_di_depan():
    depan = _depan(_halaman())
    daftar = re.findall(r"<a [^>]*data-tka-daftar[^>]*>", depan)
    assert len(daftar) == 3 and all('class="tka-tombol" href="/daftar?untuk=tka"' in t for t in daftar)
    assert re.findall(r'class="(tka-tombol[^"]*)"', depan) == [
        "tka-tombol", "tka-tombol tka-teal", "tka-tombol", "tka-tombol"]  # koral hanya untuk daftar; teal = "Lihat caranya"
    kuis = re.findall(r"<button [^>]*data-tka-coba[^>]*>", depan)
    assert len(kuis) == 1 and 'class="tka-teks"' in kuis[0]  # sekali saja; di bawah cukup tautan WhatsApp
    assert depan.index("data-tka-daftar") < depan.index("data-tka-coba")
    assert not any(s.tanya in depan for s in tka_kuis.KUIS) and "tka-op" not in depan


def test_jalan_ke_tryout_ada_tanpa_js():
    assert 'href="/tka/tryout/1"' in _depan(_halaman()).split("<noscript>", 1)[1].split("</noscript>", 1)[0]


def test_dari_diteruskan_ke_tryout_dan_daftar_dengan_penanda_tka():
    hasil = pantauan_asal.teruskan_sumber(L.halaman(None, HARGA), "iklan").decode("utf-8")
    tombol = re.findall(r"<a [^>]*data-tka-tryout[^>]*>", hasil)
    assert tombol and all('href="/tka/tryout/1?dari=iklan"' in t for t in tombol)
    assert 'href="/daftar?untuk=tka&amp;dari=iklan">Daftar gratis</a>' in hasil
    assert 'href="/daftar?untuk=tka"' not in hasil


def test_satu_satunya_tautan_luar_adalah_bagikan_whatsapp():
    badan = _badan(_halaman())
    luar = re.findall(r'<a [^>]*href="(?:https?:)?//[^>]*>', badan)
    assert len(luar) == 1
    assert 'target="_blank"' in luar[0] and 'rel="noopener"' in luar[0]
    alamat = urllib.parse.urlparse(re.search(r'href="([^"]+)"', luar[0]).group(1))
    assert (alamat.scheme, alamat.netloc, alamat.path) == ("https", "wa.me", "/")  # tanpa nomor tujuan
    pesan = urllib.parse.parse_qs(alamat.query)["text"][0]
    assert pesan.endswith(brand.URL_SITUS + "/tka?dari=wa#kuis") and "5 soal" in pesan


def test_tautan_lain_relatif():
    badan = _badan(_halaman())
    for jalur in ("/masuk", "/syarat-penggunaan", "/kebijakan-privasi"):
        assert f'href="{jalur}"' in badan


def test_urutan_bagian():
    badan = _badan(_halaman())
    penanda = ("TKA Matematika kelas 6", "Bun, yang ini aku nggak ngerti.", "bingung mulai dari mana", "data-tka-daftar",
               "Mau anak coba dulu? 5 soal, tanpa daftar", "Hasil yang Bunda lihat", "Mulai dari sini",
               "Malam ini cukup satu materi dulu.", "Lihat caranya", "Oh, gitu caranya, Bun.", "Semuanya gratis",
               "Pelan-pelan sampai April", "Tanggal TKA SD/MI 2027", "Apakah harus daftar dulu?", "Kirim 5 soal ke WhatsApp anak",
               'id="tka-kuis"', "Syarat Penggunaan", "Jagomat bukan penyelenggara TKA")
    letak = [badan.index(p) for p in penanda]
    assert letak == sorted(letak)


def test_tanggal_penting():
    depan = _depan(_halaman())
    for teks in ("6 Jan sampai 7 Feb", "5 sampai 8 April", "10 Mei 2027",
                 "Tanggal bisa berubah. Pastikan lagi ke sekolah."):
        assert teks in depan


@pytest.mark.parametrize("dibuang", ("Jam delapan malam", "Rp0", "tka-ombak", "tka-lekat", "tka-malam", "tka-harga"))
def test_bagian_lama_tidak_tersisa(dibuang):
    assert dibuang not in _halaman()


@pytest.mark.parametrize("terlarang", (
    "Cek Kemampuan", "Peta Kemampuan", "49.000", "testimoni", "hitung mundur", "Draf", "window.claude",
    "claude:search", "Contoh:", "lemah", "gagal", "mengerjakan ulang", "nilai naik", "pasti naik",
))
def test_tidak_memuat_yang_dilarang(terlarang):
    badan = _badan(_halaman())
    assert terlarang.lower() not in badan.lower()
    assert terlarang not in SKRIP_TKA


def test_tanpa_em_dash_di_isi_tka():
    assert "—" not in _badan(_halaman()).split('<div class="tka-kaki">', 1)[0]  # kaki bersama di luar halaman ini


def test_harga_mini_class_dari_argumen():
    butir = _butir_tanya(_halaman({"mini": 350_000, "private": 720_000}), L.FAQ_GURU)
    for teks in ("Mini Class Rp350.000 per bulan", "paling banyak 5 anak", "yang gratis tetap gratis"):
        assert teks in butir
    badan = _badan(_halaman({"mini": 350_000, "private": 720_000}))
    assert "Rp300.000" not in badan and "Rp720.000" not in badan and "Private" not in badan


@pytest.mark.parametrize("harga", ({"mini": 300_000}, {"mini": 300_000, "private": None},
                                   {"mini": 300_000, "private": 0}))
def test_private_kosong_tidak_menghilangkan_mini_class(harga):
    assert "Mini Class Rp300.000 per bulan" in _butir_tanya(_halaman(harga), L.FAQ_GURU)


@pytest.mark.parametrize("harga", (
    None, {}, {"private": 640_000}, {"mini": None, "private": 640_000}, {"mini": 0}, {"mini": -1},
    {"mini": "300000"}, {"mini": 300_000.0}, {"mini": True},
))
def test_harga_mini_tidak_sah_butir_guru_hilang(harga):
    badan = _badan(_halaman(harga))
    assert L.FAQ_GURU not in badan and "Mini Class" not in badan and "per bulan" not in badan
    assert "Apakah harus daftar dulu?" in badan


def test_contoh_hasil_memakai_sebaran_30_soal():
    assert [k[2] for k in L.CONTOH_HASIL] == [11, 17, 2]
    depan = _depan(_halaman())
    assert "<b>20</b> dari 30 soal tepat" in depan
    for teks in ("9 dari 11", "9 dari 17", "2 dari 2"):
        assert f"<span>{teks}</span>" in depan
    assert "<span>Mulai dari sini</span><b>Keliling, luas, satuan, volume</b>" in depan
    assert '<p class="tka-kecil">Contoh. Coba tekan materinya.</p>' in depan


def test_halaman_depan_sedikit_tulisan():
    """Permintaan Pemilik 31 Des 2026: pembaca tidak suka teks panjang. Jawaban tanya jawab tertutup tidak dihitung."""
    terbuka = re.sub(r'<div class="tka-tanya-jawab">.*?</details></div>', " ", _depan(_halaman()), flags=re.S)
    kata = re.findall(r"\w[\w.]*", html.unescape(re.sub(r"<[^>]+>", " ", terbuka)))
    assert 100 < len(kata) <= 220, len(kata)


def test_tanya_jawab_tertutup_dan_janji_data():
    isi = _halaman()
    assert "<details open" not in isi
    butir = _butir_tanya(isi, L.FAQ_DATA)
    for teks in ("hanya ada di perangkat yang dipakai", "tidak dikirim ke Jagomat", "nama panggilan",
                 "yang disimpan data yang Bunda isi", 'href="/kebijakan-privasi"'):
        assert teks in butir
    for teks in ("Tidak wajib dan tidak menentukan kelulusan", "Mendikdasmen", "jalur prestasi"):
        assert teks in _butir_tanya(isi, "Apakah TKA wajib dan menentukan kelulusan?")
    assert "Bukan. Semua soal dibuat Jagomat." in _butir_tanya(isi, "Apakah ini soal resmi TKA?")
    assert "perlu akun gratis" in _butir_tanya(isi, "Apakah harus daftar dulu?")


def test_layar_hasil_disiapkan_server():
    hasil = _badan(_halaman()).split('id="tka-hasil"', 1)[1].split("</section>", 1)[0]
    for teks in ("Baru 5 soal, jadi anggap ini gambaran awal.", "Lanjut ke tryout, 10 soal dulu",
                 "Simpan bahan TKA-nya", "Ulangi 5 soal", 'href="/daftar?untuk=tka"', 'href="/tka/tryout/1"'):
        assert teks in hasil
    assert hasil.count("data-tka-cap") == len(tka_kuis.KUIS) == 5


def test_tanpa_form_dan_maskot_terdaftar():
    badan = _badan(_halaman())
    assert "<form" not in badan and "<input" not in badan
    sumber = re.findall(r'src="/aset/([^"]+)"', badan)
    assert sumber and all(s in brand.ASET for s in sumber)


def test_skrip_berhash_csp():
    isi = L.halaman(None, HARGA)
    sidik = base64.b64encode(hashlib.sha256(SKRIP_TKA.encode("utf-8")).digest()).decode("ascii")
    assert f"<script>{SKRIP_TKA}</script>".encode("utf-8") in isi
    assert f"'sha256-{sidik}'" in web.csp_tautan(isi)


@pytest.mark.parametrize("terlarang", (
    "innerHTML", "outerHTML", "insertAdjacentHTML", "fetch(", "localStorage", "sessionStorage", "XMLHttpRequest",
    "sendBeacon", "eval(", "href",
))
def test_skrip_tanpa_jaringan_penyimpanan_dan_tautan(terlarang):
    assert terlarang not in SKRIP_TKA


# --- soal kuis ------------------------------------------------------------------

def _rapikan(tanya: str) -> str:
    return re.sub(r"[^a-z0-9¾]", "", tanya.lower())


def test_soal_kuis_berbeda_dari_semua_soal_tryout():
    tryout = tka_data_1.SOAL + tka_data_2.SOAL + tka_data_3.SOAL
    assert len(tryout) == 90
    kuis = [_rapikan(s.tanya) for s in tka_kuis.KUIS + (tka_kuis.CONTOH,)]
    assert len(set(kuis)) == 6
    assert not set(kuis) & {_rapikan(s.tanya) for s in tryout}


def test_urutan_materi_dan_tiga_soal_lama_tidak_berubah():
    assert [s.materi for s in tka_kuis.KUIS] == ["Persen", "Keliling", "Pecahan senilai", "Waktu", "Membaca data"]
    persen, pecahan, data = tka_kuis.KUIS[0], tka_kuis.KUIS[2], tka_kuis.KUIS[4]
    assert persen.tanya == "Harga sebuah tas Rp150.000. Toko memberi potongan 20%. Berapa yang harus dibayar?"
    assert persen.opsi == ("Rp30.000", "Rp120.000", "Rp130.000", "Rp148.000") and persen.kunci == (1,)
    assert pecahan.tanya == "Mana saja yang nilainya sama dengan ¾?"
    assert pecahan.opsi == ("0,75", "34%", "6/8", "75%") and pecahan.kunci == (0, 2, 3)
    assert data.tanya == "Diagram buku yang dipinjam dari perpustakaan. Benar atau salah?"
    assert data.opsi == ("Rata-ratanya 15 buku sehari", "Pinjaman Selasa dua kali Senin",
                         "Kamis lebih banyak 12 buku dari Rabu")
    assert data.kunci == (1, 0, 1)


def _angka(sisi: str) -> Fraction:
    """Nilai satu ruas hitungan bertulisan Indonesia (titik ribuan, koma desimal, persen)."""
    teks = re.sub(r"\s*m²?$", "", sisi.strip())
    teks = re.sub(r"(?<=\d)\.(?=\d{3})", "", teks)
    teks = re.sub(r"(?<=\d),(?=\d)", ".", teks)
    for lama, baru in (("¾", "(3/4)"), ("×", "*"), ("÷", "/"), ("−", "-"), ("%", "/100")):
        teks = teks.replace(lama, baru)

    def nilai(simpul) -> Fraction:
        if isinstance(simpul, ast.BinOp):
            return _OPERATOR[type(simpul.op)](nilai(simpul.left), nilai(simpul.right))
        return Fraction(str(simpul.value))

    return nilai(ast.parse(teks, mode="eval").body)


def test_setiap_hitungan_di_langkah_benar():
    diperiksa = 0
    for soal in tka_kuis.KUIS + (tka_kuis.CONTOH,):
        assert 1 <= len(soal.langkah) <= 3
        for keterangan, hitungan in soal.langkah:
            assert 2 <= len(keterangan.split()) <= 5, keterangan
            for klausa in (k for k in hitungan.split(", ") if "=" in k):
                assert len({_angka(sisi) for sisi in klausa.split("=")}) == 1, klausa
                diperiksa += 1
    assert diperiksa == 11  # film tidak memakai "=", diperiksa tersendiri


def test_kunci_persen_keliling_dan_pecahan_benar_secara_hitungan():
    persen, keliling, pecahan = tka_kuis.KUIS[:3]
    rupiah = [int(o[2:].replace(".", "")) for o in persen.opsi]
    assert [n for n, r in enumerate(rupiah) if r == 150_000 - 150_000 * 20 // 100] == list(persen.kunci)
    assert [n for n, o in enumerate(keliling.opsi) if int(o.split()[0]) == 2 * (12 + 8)] == list(keliling.kunci)
    assert [n for n, o in enumerate(pecahan.opsi) if _angka(o) == Fraction(3, 4)] == list(pecahan.kunci)


def test_contoh_pembahasan_benar_dan_tampil():
    soal, depan = tka_kuis.CONTOH, _depan(_halaman())
    rupiah = [int(o[2:].replace(".", "")) for o in soal.opsi]
    assert [n for n, r in enumerate(rupiah) if r == 100_000 - 4 * 18_000] == list(soal.kunci)
    assert tka_kuis.CONTOH_JAWABAN_ANAK not in soal.kunci
    assert "<span>Yang tepat</span><b>Rp28.000</b>" in depan and "<span>Jawaban anak</span><b>Rp72.000</b>" in depan


def test_kunci_dan_langkah_waktu_benar():
    waktu = tka_kuis.KUIS[3]
    lama = (17 * 60 + 15) - (15 * 60 + 40)
    menit = [int(a) * 60 + int(b) for a, b in (re.findall(r"\d+", o) for o in waktu.opsi)]
    assert [n for n, m in enumerate(menit) if m == lama] == list(waktu.kunci)
    assert [hitungan for _, hitungan in waktu.langkah] == ["1 jam", "35 menit"] and lama == 60 + 35


def test_kunci_membaca_data_dan_diagram_benar():
    data = tka_kuis.KUIS[4]
    buku = dict(tka_kuis.DATA_BUKU)
    benar = (sum(buku.values()) / len(buku) == 15, buku["Sel"] == 2 * buku["Sen"], buku["Kam"] - buku["Rab"] == 12)
    assert data.kunci == tuple(int(b) for b in benar)
    for hari, jumlah in tka_kuis.DATA_BUKU:
        assert f"{hari} {jumlah}" in data.gambar.split("<title>", 1)[1].split("</title>", 1)[0]


def test_gambar_kuis_svg_statis_berjudul_tanpa_hex():
    bergambar = [s for s in tka_kuis.KUIS if s.gambar]
    assert [s.materi for s in bergambar] == ["Keliling", "Membaca data"]
    for soal in bergambar:
        assert soal.gambar.startswith("<svg") and "<title>" in soal.gambar
        assert not re.search(r"#[0-9a-fA-F]{3,8}|style=|<script", soal.gambar)
        assert soal.gambar in _halaman()
