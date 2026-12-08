"""S4 Konten (5 Des 2026): tampilan Kurikulum dan Cetakan ikut mockup, markup per layar dikunci unit kecil."""
import admin_kurikulum_cetakan_pages as cetakan
import admin_kurikulum_merdeka_pages as kurikulum


def test_chip_kurikulum_menampilkan_cambridge_dan_osn_sebagai_nanti():
    html = kurikulum._chip_kurikulum()
    assert 'class="admin-chip admin-chip-nanti" aria-disabled="true">Cambridge · nanti</span>' in html
    assert "OSN (pengayaan) · nanti" in html
    assert 'aria-current="true">Merdeka</span>' in html


def test_daftar_cetakan_kosong_memakai_keadaan_kosong_bermaskot():
    html = cetakan._bagian_daftar([])
    assert "admin-kosong-maskot" in html
    assert "Belum ada cetakan untuk bab ini." in html
    assert "Cetakan bab ini" not in html


def test_bagian_baru_dengan_pratinjau_berdampingan_dalam_dua_kolom():
    html = cetakan._bagian_baru_dan_pratinjau(None, None, ())
    assert html.startswith('<div class="kur-cetakan-dua">')
    assert "Pratinjau 0 soal dari cetakan ini" in html


def test_bagian_baru_tanpa_pratinjau_tidak_membungkus_kolom():
    assert "kur-cetakan-dua" not in cetakan._bagian_baru_dan_pratinjau(None, None, None)
