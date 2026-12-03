"""Format Ringkasan Serah Terima (lima bagian berlabel) dan tampilannya untuk guru."""
from __future__ import annotations

import pytest

import guru_murid_tab as tab
import serah_terima_format as sf
import serah_terima_tampil as stv

BAGIAN_CONTOH = {
    "kuasai": "Pecahan dasar.",
    "latih": "Soal cerita.",
    "sulit": "Mudah teralihkan.",
    "cara": "Gambar batang.",
    "lanjut": "Pola bilangan.",
}


def test_gabung_selalu_lima_baris_berlabel_urut_meski_bagian_kosong():
    teks = sf.gabung({"latih": "x"})

    assert teks.split("\n") == [
        "Sudah dikuasai:", "Perlu latihan: x", "Kesulitan anak:", "Cara yang efektif:", "Rekomendasi:",
    ]


def test_gabung_memadatkan_baris_baru_dan_spasi_di_dalam_isi():
    teks = sf.gabung({"kuasai": "  Baris satu\r\n\tbaris dua  \n"})

    assert teks.split("\n")[0] == "Sudah dikuasai: Baris satu baris dua"
    assert len(teks.split("\n")) == 5


def test_gabung_lalu_urai_mengembalikan_bagian_yang_sama():
    assert sf.urai(sf.gabung(BAGIAN_CONTOH)) == BAGIAN_CONTOH


def test_urai_menerima_baris_terakhir_kosong_setelah_strip_seperti_simpan():
    teks = sf.gabung({"kuasai": "A"}).strip()

    assert sf.urai(teks) == {"kuasai": "A", "latih": "", "sulit": "", "cara": "", "lanjut": ""}


@pytest.mark.parametrize("teks", [
    None,
    "",
    "Catatan lama tanpa label.",
    "a\nb\nc\nd\ne",
    "Sudah dikuasai Tanpa titik dua\nPerlu latihan:\nKesulitan anak:\nCara yang efektif:\nRekomendasi:",
    "\n".join(sf.gabung(BAGIAN_CONTOH).split("\n")[:4]),
])
def test_urai_teks_bebas_mengembalikan_none(teks):
    assert sf.urai(teks) is None


def test_urai_label_salah_urut_mengembalikan_none():
    teks = "\n".join(reversed(sf.gabung(BAGIAN_CONTOH).split("\n")))

    assert sf.urai(teks) is None


@pytest.mark.parametrize("bagian", [{}, {"kuasai": "   \n "}])
def test_periksa_bagian_menolak_semua_bagian_kosong(bagian):
    with pytest.raises(ValueError, match="Isi minimal satu bagian ringkasan."):
        sf.periksa_bagian(bagian)


def test_periksa_bagian_menolak_lebih_dari_batas_dan_menerima_tepat_batas():
    sf.periksa_bagian({"kuasai": "x" * sf.MAKS_BAGIAN})

    with pytest.raises(ValueError, match=r"Bagian 'Sudah dikuasai' maksimal %d karakter" % sf.MAKS_BAGIAN):
        sf.periksa_bagian({"kuasai": "x" * (sf.MAKS_BAGIAN + 1)})


def test_bagian_untuk_form_menaruh_teks_lama_utuh_di_sudah_dikuasai():
    teks_lama = "Teks lama\nbaris dua"

    assert sf.bagian_untuk_form(teks_lama) == {
        "kuasai": teks_lama, "latih": "", "sulit": "", "cara": "", "lanjut": "",
    }
    assert sf.bagian_untuk_form(sf.gabung(BAGIAN_CONTOH)) == BAGIAN_CONTOH


def test_dl_bagian_meng_escape_isi_dan_menulis_tanda_untuk_bagian_kosong():
    hasil = stv.dl_bagian({"kuasai": "<b>x</b> & y", "latih": ""})

    assert "<dd>&lt;b&gt;x&lt;/b&gt; &amp; y</dd>" in hasil
    assert "<b>x</b>" not in hasil
    assert hasil.count("<dd>–</dd>") == 4
    posisi = [hasil.index("<dt>%s</dt>" % label) for label in sf.LABEL]
    assert posisi == sorted(posisi)


def test_label_terbit_memakai_tanggal_wib_dan_jatuh_ke_teks_polos_bila_tak_terbaca():
    assert stv.label_terbit("2026-12-03T10:00:00") == "Dari admin · Kamis, 3 Des"
    assert stv.label_terbit(None) == "Dari admin"
    assert stv.label_terbit("bukan-tanggal") == "Dari admin"


def test_kartu_serah_terima_tab_lama_memakai_dl_untuk_teks_berformat():
    st = {
        "id": 7, "ringkasan_teks": sf.gabung({"kuasai": "Pecahan dasar."}),
        "diterbitkan_pada": "2026-12-03T10:00:00", "dibaca_pada": None,
    }

    hasil = tab._kartu_serah_terima(st, "")

    assert "<dt>Sudah dikuasai</dt><dd>Pecahan dasar.</dd>" in hasil
    assert "Dari admin · Kamis, 3 Des" in hasil
    assert "Disusun admin dari catatan guru sebelumnya." in hasil


def test_kartu_serah_terima_tab_lama_tetap_menampilkan_teks_bebas_lama():
    st = {"id": 8, "ringkasan_teks": "Catatan lama <b>bebas</b>.", "diterbitkan_pada": None, "dibaca_pada": None}

    hasil = tab._kartu_serah_terima(st, "")

    assert "Catatan lama &lt;b&gt;bebas&lt;/b&gt;." in hasil
    assert "<dt>" not in hasil
    assert "Disusun admin dari catatan guru sebelumnya." in hasil


def test_ringkas_satu_baris_hanya_bagian_berisi_dan_teks_lama_dipadatkan():
    teks = sf.gabung({"latih": "Pecahan", "cara": "Pakai gambar\nbatang"})
    assert sf.ringkas(teks) == "Perlu latihan: Pecahan · Cara yang efektif: Pakai gambar batang"
    assert sf.ringkas("Teks  lama\nbebas") == "Teks lama bebas"


def test_batas_bagian_menampung_catatan_sesi_guru_penuh():
    import guru_catatan_aturan
    assert sf.MAKS_BAGIAN >= guru_catatan_aturan.MAKS_CATATAN
