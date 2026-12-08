"""S0 pola bersama admin (5 Des 2026): kosong bermaskot, kartu galat, tombol baris, tab sungguhan."""
import admin_pola as P


def test_ikon_galat_34_px_ikut_mockup():
    assert 'width="34" height="34"' in P._IKON_GALAT


def test_kosong_bermaskot_teks_dan_aksi_tetap():
    html = P.kosong("Belum ada <x>", "Kalimat & petunjuk", '<a href="/a">Buat</a>')
    assert 'class="admin-kosong-maskot" aria-hidden="true"' in html
    assert "/aset/mark-sederhana.svg" in html
    assert "Belum ada &lt;x&gt;" in html and "Kalimat &amp; petunjuk" in html
    assert '<a href="/a">Buat</a>' in html and "admin-kosong-langkah" in html
    assert 'role="alert"' not in html


def test_kosong_tanpa_aksi_tanpa_blok_aksi():
    assert "admin-aksi-baca" not in P.kosong("J", "K")


def test_galat_kartu_alert_dan_coba_lagi():
    html = P.galat_kartu("Gagal <b>", "Coba sebentar lagi", "/admin/x?a=1&b=2")
    assert 'role="alert"' in html and "admin-galat-kartu" in html
    assert "Gagal &lt;b&gt;" in html
    assert 'href="/admin/x?a=1&amp;b=2"' in html and P.COPY_COBA_LAGI in html
    assert "mark-sederhana" not in html


def test_galat_kartu_tanpa_alamat_muat_ulang():
    assert 'href=""' in P.galat_kartu("J", "K")


def test_tombol_baris_kelas_tombol_kecil():
    html = P.tombol_baris("Detail", '/admin/a?"x')
    assert 'class="admin-tombol admin-tombol-sekunder admin-tombol-kecil"' in html
    assert "&quot;x" in html and ">Detail</a>" in html


def test_tab_baris_role_dan_aria_selected():
    html = P.tab_baris("Bagian <t>", [("Ringkasan", "?tab=a", True), ("Riwayat & log", "?tab=b", False)])
    assert 'role="tablist" aria-label="Bagian &lt;t&gt;"' in html
    assert html.count('role="tab"') == 2
    assert 'href="?tab=a" aria-selected="true" aria-current="page">Ringkasan' in html
    assert 'href="?tab=b" aria-selected="false">Riwayat &amp; log' in html


def test_css_kosong_dan_tab_terpasang():
    import admin_style_components as C
    import design_tokens as T
    css = C.gaya_komponen(T)
    assert ".admin-kosong-maskot" in css and ".admin-galat-kartu" in css
    assert '.admin-tab[aria-selected="true"]' in css
