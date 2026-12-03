"""Pintu ke rute berlogin di halaman orang tua (4e-2): akun memakai tautan biasa; jalur tautan tidak memuat href ke rute berlogin."""
import orang_tua_pintu as pintu

NOMOR = "https://wa.me/6281200000001"
RUTE_BERLOGIN = "/murid/paket/pilih"


def test_jalur_akun_memakai_tautan_biasa_ke_rute_berlogin():
    # Arrange / Act
    isi = pintu.tautan_akun(RUTE_BERLOGIN, "Lanjut", baca_saja=False, nomor_wa=NOMOR, gaya="ortu-tombol-st")
    # Assert
    assert isi == f'<a class="ortu-tombol-st" href="{RUTE_BERLOGIN}">Lanjut</a>'


def test_jalur_tautan_dengan_nomor_memakai_wa_admin_tanpa_rute_berlogin():
    # Arrange / Act
    isi = pintu.tautan_akun(RUTE_BERLOGIN, "Lanjut", baca_saja=True, nomor_wa=NOMOR, gaya="ceria-tombol")
    # Assert
    assert f'href="{NOMOR}"' in isi and 'target="_blank"' in isi and RUTE_BERLOGIN not in isi
    assert pintu.COPY_HUBUNGI_ADMIN in isi


def test_jalur_tautan_tanpa_nomor_memakai_kalimat_tanpa_href():
    # Arrange / Act
    isi = pintu.tautan_akun(RUTE_BERLOGIN, "Lanjut", baca_saja=True, nomor_wa="")
    # Assert
    assert "href" not in isi and pintu.COPY_MINTA_BUKA_AKUN in isi


def test_teks_dan_alamat_di_escape_di_jalur_akun():
    # Arrange / Act
    isi = pintu.tautan_akun(RUTE_BERLOGIN + "?a=1&b=2", '<b>"x"</b>', baca_saja=False)
    # Assert
    assert "<b>" not in isi and "&lt;b&gt;" in isi and "?a=1&amp;b=2" in isi
