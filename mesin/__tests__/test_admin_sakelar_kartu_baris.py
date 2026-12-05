"""Kartu bergaya baris di Pengaturan layanan (mockup sakelar): area Pesan, pembayaran, pendaftaran, dukungan."""
import re

import admin_launch_pages as launch
import admin_pages as pages
import admin_registration as reg
import admin_sakelar_pages as sak
from admin_style import GAYA_ADMIN
import admin_komponen as komponen
import feature_switch as fs
import support_settings as ss

PENGGAL_DETAILS = re.compile(r"<(/?)details\b[^>]*>")


def _config():
    return ss.KonfigurasiDukungan("082137111988", ss.JAM_AWAL, 1, 3, 4, 1790000000, "akun_x")


def _ringkas(tahap="checkout", dukungan=True):
    return {
        "admin": "Siap", "pembayaran": "Terkonfigurasi", "backup": "Belum terverifikasi",
        "backup_cutoff": None, "dukungan_config": _config() if dukungan else None,
        "pembayaran_config": {"tahap": tahap, "revisi": 3},
        "pembayaran_kesiapan": {k: True for k in ("provider_produksi", "callback", "recovery", "kebijakan")},
        "ai": (), "ai_gagal": 0,
    }


def _form_pembayaran():
    return launch.formulir(
        "pembayaran", "c", "t",
        '<label>Tahap tujuan<select name="tahap"><option value="checkout">Checkout</option></select></label>',
        "Terapkan perubahan tahap",
    )


def _status(dibuka=True):
    return reg.StatusPendaftaran(True, dibuka, "closed_maintenance", 3)


def _details_utuh(isi, awal):
    """Potongan satu <details> dari `awal` sampai penutupnya; <details> bersarang dihitung kedalamannya."""
    kedalaman = 0
    for cocok in PENGGAL_DETAILS.finditer(isi, awal):
        kedalaman += -1 if cocok.group(1) else 1
        if kedalaman == 0:
            return isi[awal:cocok.end()]
    raise AssertionError("details tidak tertutup")


def _baris_ubah(isi):
    """Semua blok <details class="admin-baris-ubah"> utuh di isi, sesuai urutan kemunculan."""
    return [_details_utuh(isi, m.start()) for m in re.finditer(r'<details class="admin-baris-ubah">', isi)]


def _kartu(isi, sid):
    awal = isi.index('<section class="admin-kartu admin-kartu-baris" id="%s"' % sid)
    return isi[awal:isi.index("</section>", awal) + len("</section>")]


def test_wa_antrean_aktif_pindah_ke_area_pesan_di_antara_latihan_dan_panel_guru():
    urutan = [id_ for id_, _judul, _anggota in sak.AREA]
    areas = {id_: (judul, anggota) for id_, judul, anggota in sak.AREA}

    assert areas["pesan"] == ("Pesan", ("wa_antrean_aktif",))
    assert "wa_antrean_aktif" not in areas["kelas-jadwal"][1]
    assert urutan[urutan.index("latihan-harian"):urutan.index("panel-guru") + 1] == [
        "latihan-harian", "pesan", "panel-guru"]


def test_area_pesan_dirender_berurutan_setelah_latihan_harian():
    daftar = [fs.Sakelar(n, True, 1, "db") for n in fs.NAMA_SAKELAR]
    isi = sak.bagian(daftar, boleh=frozenset(fs.NAMA_SAKELAR), token=("c", "t")).tabel

    assert '<h2>Pesan</h2>' in isi
    assert isi.index('id="latihan-harian"') < isi.index('id="pesan"') < isi.index('id="panel-guru"')


def test_kartu_pembayaran_satu_baris_dengan_ubah_status_terlipat_dan_teknis_di_dalamnya():
    kartu = _kartu(launch.operasional(_ringkas(), _form_pembayaran(), ""), "pembayaran")

    assert 'class="admin-kartu admin-kartu-baris"' in kartu
    assert "<h2>Pembayaran QRIS (Midtrans)</h2>" in kartu
    assert kartu.count('<li class="admin-sakelar-baris">') == 1
    assert "<strong>Status sekarang: Buka</strong>" in kartu
    [ubah] = _baris_ubah(kartu)
    assert '<span class="admin-ubah-tutup">Ubah status</span>' in ubah
    assert 'action="/admin/layanan/pembayaran"' in ubah and 'name="reauth"' in ubah
    assert ubah.index("<form") < ubah.index('<details class="admin-detail-teknis">')


def test_kartu_pembayaran_tanpa_form_tanpa_blok_ubah_dan_teknis_tetap_terlipat():
    kartu = _kartu(launch.operasional(_ringkas(), "", ""), "pembayaran")

    assert "admin-baris-ubah" not in kartu and 'name="reauth"' not in kartu
    assert kartu.count('<li class="admin-sakelar-baris">') == 1
    assert "Kunci rahasia hanya dipasang di server" in kartu
    assert '<details class="admin-detail-teknis">' in kartu
    assert "Tahap internal: checkout · revisi 3." in kartu


def test_kartu_pendaftaran_dua_baris_ubah_dan_lihat_pratinjau():
    isi = pages.render_bagian_pendaftaran(_status(), csrf="c", token="t")

    assert 'class="admin-kartu admin-kartu-baris" id="pendaftaran" aria-labelledby="judul-pendaftaran"' in isi
    assert '<h2 id="judul-pendaftaran">' in isi and "Pendaftaran mandiri</h2>" in isi and ">Dibuka</span>" in isi
    ubah = _baris_ubah(isi)
    assert len(ubah) == 2
    assert '<span class="admin-ubah-tutup">Ubah</span>' in ubah[0] and 'action="/admin/pendaftaran"' in ubah[0]
    assert '<span class="admin-ubah-tutup">Lihat pratinjau</span>' in ubah[1] and 'class="admin-pratinjau"' in ubah[1]
    assert "Perubahan tidak memengaruhi login yang sudah ada." in isi
    assert "Yang dilihat calon pengguna jika pendaftaran ditutup." in isi


def test_kartu_pendaftaran_ditutup_memakai_titik_netral_dan_badge_ditutup():
    isi = pages.render_bagian_pendaftaran(_status(dibuka=False), csrf="c", token="t")

    assert "admin-titik-netral" in isi and ">Ditutup</span>" in isi


def test_pendaftaran_baca_saja_satu_baris_tanpa_blok_ubah():
    isi = sak.halaman_pendaftaran_baca(True)

    assert 'id="pendaftaran"' in isi and "Pendaftaran mandiri</h2>" in isi and ">Dibuka</span>" in isi
    assert "admin-baris-ubah" not in isi and "<form" not in isi
    assert isi.count('<li class="admin-sakelar-baris">') == 1 and "Pendaftaran baru" in isi
    assert sak.COPY_TANPA_SESI in isi


def test_kartu_dukungan_blok_isi_dan_satu_baris_ubah_kontak():
    kartu = _kartu(launch.operasional(_ringkas(), "", launch.formulir_dukungan("c", "t", _config())), "dukungan")

    assert 'class="admin-kartu admin-kartu-baris"' in kartu
    assert "<h2>Dukungan pengguna</h2>" in kartu and ">Siap</span>" in kartu
    assert '<div class="admin-kartu-baris-isi"><dl class="admin-rincian">' in kartu
    assert "Nomor yang tampil di halaman bantuan dan pesan otomatis." in kartu
    [ubah] = _baris_ubah(kartu)
    assert '<span class="admin-ubah-tutup">Ubah kontak</span>' in ubah
    assert 'action="/admin/layanan/dukungan"' in ubah


def test_kartu_dukungan_belum_siap_tanpa_baris_dan_tanpa_form():
    kartu = _kartu(launch.operasional(_ringkas(dukungan=False), "", ""), "dukungan")

    assert "<h2>Dukungan pengguna</h2>" in kartu and ">Belum siap</span>" in kartu
    assert launch.COPY_DUKUNGAN_BELUM in kartu
    assert "<ul" not in kartu and "admin-baris-ubah" not in kartu


def test_halaman_baca_saja_tanpa_blok_ubah_di_semua_kartu():
    daftar = [fs.Sakelar(n, False, 0, "env") for n in fs.NAMA_SAKELAR]
    isi = launch.operasional(_ringkas(), "", "", sakelar=sak.bagian(daftar),
                             pendaftaran=sak.halaman_pendaftaran_baca(True))

    assert "admin-baris-ubah" not in isi and "<form" not in isi
    assert "Tampilan baca-saja" in isi


def test_baris_aksi_meng_escape_judul_dan_label_dan_tanpa_isi_tanpa_details():
    baca = komponen.baris_aksi("<b>Judul</b>", "<p>ket</p>", "Ubah", "")
    ubah = komponen.baris_aksi("Judul", "", "<i>Ubah</i>", "<form></form>")

    assert "&lt;b&gt;Judul&lt;/b&gt;" in baca and "<details" not in baca
    assert "&lt;i&gt;Ubah&lt;/i&gt;" in ubah and "<details class=\"admin-baris-ubah\">" in ubah


def test_gaya_admin_memuat_aturan_kartu_baris_dan_blok_ubah():
    for aturan in (".admin-kartu.admin-kartu-baris {", ".admin-baris-ubah > summary {",
                   ".admin-baris-ubah[open] .admin-ubah-buka {", ".admin-baris-ubah[open] > form {"):
        assert aturan in GAYA_ADMIN, aturan
