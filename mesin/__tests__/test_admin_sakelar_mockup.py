"""Sakelar ikut mockup admin-baru (P4, gap S-2 sampai S-12): kartu sandi hanya di dialog Tinjau, judul dan
catatan dialog, cari dengan label, keadaan kosong, penanda belum disimpan per baris, bar gelap, judul area, tab pil,
dan galat dengan Coba lagi. Data sintetis; tanpa DB nyata."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_launch_pages as launch  # noqa: E402
import admin_style  # noqa: E402
import admin_sakelar_pages as ui  # noqa: E402
import design_tokens as T  # noqa: E402
import feature_switch as fs  # noqa: E402
import pengaturan_les as pl  # noqa: E402

TOKEN = ("csrf-sintetis", "tinjauan-sintetis")
SEMUA_BOLEH = frozenset(fs.NAMA_SAKELAR) | frozenset(ui.KUNCI_LES)


def _daftar():
    return tuple(fs.Sakelar(nama, False, 0, "env") for nama in fs.NAMA_SAKELAR)


def _nilai_les():
    return {kunci: data[1] for kunci, data in pl.DEFINISI.items()}


def _tabel(token=TOKEN, boleh=SEMUA_BOLEH):
    return ui.bagian(_daftar(), boleh=boleh, token=token, les=_nilai_les()).tabel


def test_kartu_sandi_dan_simpan_hanya_ada_di_dalam_dialog_tinjau():
    isi = _tabel()
    buka, tutup = isi.index("<dialog"), isi.index("</dialog>")
    assert isi.count('name="reauth"') == 1 and isi.count('type="submit"') == 1
    assert buka < isi.index('name="reauth"') < tutup
    assert buka < isi.index(">Simpan perubahan</button>") < tutup
    assert "data-tempat-simpan" not in isi


def test_dialog_tinjau_memakai_judul_dan_catatan_mockup():
    isi = _tabel()
    assert '<h2 id="tinjau-sakelar-judul">Simpan perubahan?</h2>' in isi
    assert "Semua disimpan sekaligus. Jika ada yang gagal, tidak ada yang berubah." in isi
    assert '"judulBerubah": "Simpan {n} perubahan?"' in ui.SKRIP_KONFIRMASI_SAKELAR


def test_judul_area_memakai_nama_pendek_mockup():
    isi = _tabel()
    assert "<h2>Penjualan</h2>" in isi
    assert "<h2>Kelas &amp; jadwal</h2>" in isi
    assert "<h2>Fitur belajar</h2>" in isi


def test_cari_bergaya_input_admin_berlabel_dan_tanpa_tombol_cari():
    isi = _tabel()
    assert '<label class="admin-cari"><span class="admin-sr">Cari sakelar</span><input type="search"' in isi
    assert 'placeholder="Cari sakelar, misalnya transfer"' in isi
    assert ">Cari</button>" not in isi  # daftar tersaring saat diketik
    assert 'data-cari-hapus style="display:none">Hapus</button>' in isi


def test_keadaan_tidak_ada_yang_cocok_tersembunyi_dengan_tampilkan_semua():
    isi = _tabel()
    assert '<div data-kosong hidden>' in isi and "Tidak ada sakelar yang cocok" in isi
    assert "data-tampil-semua>Tampilkan semua</button>" in isi


def test_penanda_belum_disimpan_hanya_untuk_baris_yang_bisa_diubah():
    assert _tabel().count("data-ubah-baris hidden") == len(SEMUA_BOLEH)
    assert _tabel(token=None, boleh=frozenset()).count("data-ubah-baris") == 0


def test_subjudul_tab_layanan_ditukar_lewat_skrip():
    """Subjudul kepala ikut tab: Layanan menyebut isi tabnya, Sakelar kalimat lengkap."""
    assert ui.SUB_LAYANAN == 'Kesiapan pembayaran, pendaftaran mandiri, dan kontak bantuan.'
    assert '"subLayanan": ' + json.dumps(ui.SUB_LAYANAN) in ui.SKRIP_KONFIRMASI_SAKELAR
    assert ".admin-kepala .admin-sub" in ui.SKRIP_KONFIRMASI_SAKELAR


def test_bar_simpan_berlatar_navy_dari_token():
    """Bar simpan tanpa warna inline; latarnya token bilah yang ikut tema terang dan gelap."""
    assert 'style="background' not in _tabel()
    assert 'background: %s; color: %s' % (T.ADMIN_BILAH_LATAR, T.ADMIN_BILAH_TEKS) in admin_style.GAYA_ADMIN


def test_tombol_i_berpasangan_dengan_panel_yang_mulai_tersembunyi():
    isi = _tabel()
    for id_ in [ui.id_kartu(nama) for nama in fs.NAMA_SAKELAR] + [ui.id_baris(kunci) for kunci in ui.KUNCI_LES]:
        assert 'aria-controls="ket-%s"' % id_ in isi, id_
        assert '<div id="ket-%s" hidden style="' % id_ in isi, id_


def test_galat_sakelar_memakai_kartu_galat_dengan_coba_lagi():
    isi = ui.halaman_galat()
    assert 'role="alert"' in isi and "Sakelar tidak bisa dibaca" in isi
    assert 'href="/admin/sakelar">Coba lagi</a>' in isi
    assert "<form" not in isi


def test_tab_layanan_punya_gaya_sendiri_bukan_pil_filter():
    isi = launch._tab_sakelar()
    assert isi.count('class="admin-sakelar-tab" type="button" role="tab"') == 2
    assert 'aria-selected="true" data-tab="sakelar">Sakelar</button>' in isi
    assert 'aria-selected="false" data-tab="layanan"' in isi
    assert "admin-sakelar-pil" not in isi and "aria-pressed" not in isi


def test_dampak_tampil_di_baris_dan_akibat_mati_di_panel_i():
    isi = _tabel()
    for id_ in [ui.id_kartu(nama) for nama in fs.NAMA_SAKELAR] + [ui.id_baris(kunci) for kunci in ui.KUNCI_LES]:
        baris = isi.split('id="%s"' % id_, 1)[1].split("</li>", 1)[0]
        tampak, panel = baris.split('<div id="ket-%s" hidden' % id_, 1)
        assert "<b>Saat hidup:</b>" in tampak and "<b>Saat mati:</b>" not in tampak, id_
        assert "<b>Saat mati:</b>" in panel and "<b>Saat hidup:</b>" not in panel, id_


def test_pil_belum_disimpan_tersembunyi_sampai_ada_perubahan():
    assert 'data-filter="berubah" aria-pressed="false" hidden>Belum disimpan 0</button>' in _tabel()
    skrip = ui.SKRIP_KONFIRMASI_SAKELAR
    assert "BERUBAH_PIL.hidden=n===0" in skrip
    assert "if(n===0){KEADAAN='semua';}terapkanFilter();" in skrip  # filter tidak tertinggal di pil yang hilang


KAIT_SKRIP = ("data-kosong", "data-tampil-semua", "data-cari-hapus", "data-ubah-baris",
                "data-daftar-ubah", "data-bar-teks", "data-info")


def test_skrip_memakai_kait_yang_dirender_markup():
    markup = _tabel()
    for kait in KAIT_SKRIP:
        assert kait in markup and kait in ui.SKRIP_KONFIRMASI_SAKELAR, kait
