"""Temuan uji admin 16 Des 2026: keterangan Isian di Latihan, chip "hampir habis", catatan hapus login guru.

Semua murni (tanpa server/DB): render HTML dan aturan CSS yang dipakai halaman.
"""
import re

import admin_guru_akun as G
import admin_guru_akun_pages as guru_ui
import admin_lomba_pages as halaman
import admin_lomba_store as st
import contest_paket as PK
from admin_style import GAYA_ADMIN
from form_style import GAYA_PIL


def _aturan(gaya: str, pemilih: str) -> str:
    cocok = re.search(re.escape(pemilih) + r"\s*\{([^}]*)\}", gaya)
    assert cocok, pemilih
    return cocok.group(1)


# --- Isian di Latihan -------------------------------------------------------------------------

def test_teks_isian_latihan_mengikuti_angka_pilihan():
    # Arrange / Act
    tiga, nol = halaman.teks_isian_latihan(3), halaman.teks_isian_latihan(0)
    # Assert
    assert "3 isian dan 7 pilihan ganda" in tiga
    assert "semua 10 soal latihan pilihan ganda" in nol and "isian dan" not in nol


def test_keterangan_isian_latihan_punya_kalimat_tiap_pilihan_dan_menandai_nilai_tersimpan():
    # Arrange
    bawah, atas = PK.ISIAN_LATIHAN_RENTANG
    # Act
    isi = halaman._pilihan_isian_latihan({st.KUNCI_ISIAN_LATIHAN: "3"})
    # Assert
    assert "Pilihan 2 berarti 2 isian dan 8 pilihan ganda" not in isi
    assert 'class="lomba-isian-pilih"' in isi
    for angka in range(bawah, atas + 1):
        assert halaman.teks_isian_latihan(angka) in isi
    awal = re.findall(r'class="lomba-isian-ket lomba-isian-ket-(\d) lomba-isian-ket-awal"', isi)
    assert awal == ["3"]


def test_css_menampilkan_keterangan_untuk_setiap_nilai_isian_latihan():
    # Arrange
    bawah, atas = PK.ISIAN_LATIHAN_RENTANG
    # Act / Assert
    assert "display: none" in _aturan(GAYA_ADMIN, ".lomba-isian-ket")
    for angka in range(bawah, atas + 1):
        assert ('.lomba-isian-pilih:has(input[value="%d"]:checked) .lomba-isian-ket-%d' % (angka, angka)) in GAYA_ADMIN


# --- chip "hampir habis" pada pil ------------------------------------------------------------

def test_chip_pil_tidak_terpotong_per_huruf_dan_boleh_turun_baris():
    # Arrange / Act
    tanda = _aturan(GAYA_PIL, ".pil-tanda")
    isi_pil = _aturan(GAYA_PIL, ".pil-isi")
    # Assert
    assert "white-space: nowrap" in tanda and "flex: none" in tanda
    assert "flex-wrap: wrap" in isi_pil


# --- hapus login guru yang masih terikat lembaga ---------------------------------------------

def test_catatan_tahan_hapus_menjelaskan_bukan_nonaktif_dan_menaut_ke_lembaga():
    # Arrange / Act
    anggota = guru_ui.catatan_tahan_hapus(None, "Lembaga <Uji>")
    pemilik = guru_ui.catatan_tahan_hapus(G.PERAN_KOORDINATOR, "Lembaga Uji")
    # Assert
    assert "Hapus login tidak tersedia: akun ini masih anggota lembaga Lembaga &lt;Uji&gt;" in anggota
    assert "Nonaktifkan guru tidak menghapus login" in anggota
    assert 'href="%s"' % guru_ui.RUTE_LEMBAGA in anggota and guru_ui.LABEL_BUKA_LEMBAGA in anggota
    assert "masih pemilik lembaga" in pemilik
