"""Daftar anak ikut mockup (8 Des 2026): bilah "n anak dipilih", tanggal aktif, dan catatan nomor lengkap.

Data SINTETIS. Bilah hanya membawa centang ke alur pilihan massal yang sudah ada; tidak ada rute atau aksi baru.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_baca as B  # noqa: E402
import admin_anak_pages as P  # noqa: E402
import admin_pola  # noqa: E402

CSRF = "csrf-uji"
TOKEN_PILIH = "token-pilih-uji"
TOKEN_HALAMAN = "token-halaman-uji"
WA_SINTETIS = "6281234567890"


def _baris(**ubah):
    dasar = dict(
        id=7, nama="Anak Uji", kode="JM-K7P-4QX", kelas_sekolah=4, tingkat="P4", pemilik="akun_a",
        jumlah_sesi=3, status_paket=B.PAKET_AKTIF, paket_kode="p", paket_nama="Private 8 sesi",
        paket_berakhir="2026-12-31T00:00:00", sisa_hari=20, guru="Guru Uji", wa=WA_SINTETIS,
        tautan_dibuat="2026-11-23T00:00:00", aktivitas="2026-12-01T15:58:00", nama_ortu="Bu Uji",
    )
    return B.BarisAnak(**{**dasar, **ubah})


def _halaman(*baris, **ubah):
    dasar = dict(
        item=tuple(baris), total=len(baris), halaman=1, per_halaman=10, jumlah_halaman=1, cari="",
        filter="semua", jumlah_filter=(("semua", len(baris)),), akun_lama=(), akun_lama_total=0,
        akun_lama_halaman=1, akun_lama_jumlah_halaman=1,
    )
    return B.HalamanAnak(**{**dasar, **ubah})


def _render(data, csrf=CSRF, token_pilih=TOKEN_PILIH, token_halaman=TOKEN_HALAMAN):
    return P.render_daftar(
        data, csrf=csrf, token_bulk="token-bulk-uji", token_pilih=token_pilih,
        token_halaman=token_halaman, akun_murid={7: "murid-uji"},
    )


def test_bilah_pilih_tampil_saat_token_pilihan_lengkap():
    # Arrange
    data = _halaman(_baris())

    # Act
    isi = _render(data)

    # Assert
    assert 'id="bar-pilih"' in isi
    assert 'form="form-pilih-anak"' in isi
    assert 'action="/admin/bulk/pilih"' in isi


def test_bilah_pilih_tidak_tampil_tanpa_csrf_atau_token_pilihan():
    # Arrange
    data = _halaman(_baris())

    # Act
    tanpa_csrf = _render(data, csrf="")
    tanpa_token = _render(data, token_pilih="")

    # Assert
    assert 'id="bar-pilih"' not in tanpa_csrf
    assert 'id="bar-pilih"' not in tanpa_token


def test_bilah_pilih_tidak_tampil_tanpa_baris():
    # Arrange
    data = _halaman(total=0)

    # Act
    isi = _render(data)

    # Assert
    assert 'id="bar-pilih"' not in isi


def test_bilah_pilih_tidak_membawa_aksi_sendiri():
    # Arrange / Act
    bilah = P._bar_pilih()

    # Assert
    assert 'action="' not in bilah
    assert 'name="aksi"' not in bilah
    assert 'type="submit" form="form-pilih-anak"' in bilah


def test_skrip_bilah_memakai_checkbox_dan_form_yang_sama():
    # Arrange / Act
    skrip = P.SKRIP_PILIH

    # Assert
    assert "form-pilih-anak" in skrip
    assert "bar-pilih-batal" in skrip
    assert "<script" not in skrip.lower()
    assert "</script" not in skrip.lower()


def test_daftar_menampilkan_tanggal_aktif_sesi_terakhir():
    # Arrange
    data = _halaman(_baris(aktivitas="2026-12-01T15:58:00"))
    tanggal = admin_pola.tanggal_wib("2026-12-01T15:58:00").split(",")[0]

    # Act
    isi = _render(data)

    # Assert
    assert "aktif " + tanggal in isi


def test_tanggal_aktif_tanpa_sesi_berupa_strip():
    # Arrange / Act / Assert
    assert P._tanggal_aktif(None) == "—"


def test_catatan_nomor_lengkap_di_daftar_dan_nomor_tetap_disamarkan():
    # Arrange
    data = _halaman(_baris())

    # Act
    isi = _render(data)

    # Assert
    assert "Nomor lengkap hanya tampil di halaman detail" in isi
    assert WA_SINTETIS not in isi
    assert "+" + WA_SINTETIS not in isi
    assert "7890" in isi
