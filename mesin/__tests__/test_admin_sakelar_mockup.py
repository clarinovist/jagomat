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
    assert "<h2>Ruang Anak &amp; laporan</h2>" in isi


def test_cari_punya_label_tampak_placeholder_dan_tombol_cari_hapus():
    isi = _tabel()
    assert "Cari sakelar<input" in isi
    assert 'placeholder="Lomba, transfer, jadwal"' in isi
    assert 'data-cari-tombol>Cari</button>' in isi
    assert 'data-cari-hapus style="display:none">Hapus</button>' in isi


def test_keadaan_tidak_ada_yang_cocok_tersembunyi_dengan_tampilkan_semua():
    isi = _tabel()
    assert '<div data-kosong hidden>' in isi and "Tidak ada sakelar yang cocok" in isi
    assert "data-tampil-semua>Tampilkan semua</button>" in isi


def test_penanda_belum_disimpan_hanya_untuk_baris_yang_bisa_diubah():
    assert _tabel().count("data-ubah-baris hidden") == len(SEMUA_BOLEH)
    assert _tabel(token=None, boleh=frozenset()).count("data-ubah-baris") == 0


def test_subjudul_tab_layanan_ditukar_lewat_skrip():
    """Subjudul kepala ikut tab: Layanan memakai kalimat pendek mockup, Sakelar kalimat lengkap."""
    assert ui.SUB_LAYANAN == 'Mati = fitur tersembunyi, data tidak dihapus.'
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


def test_tab_layanan_memakai_pil_dengan_role_tab_dan_aria_pressed():
    isi = launch._tab_sakelar(3)
    assert isi.count('class="admin-sakelar-pil" type="button" role="tab"') == 2
    assert 'aria-selected="true" aria-pressed="true" data-tab="sakelar"' in isi
    assert 'aria-selected="false" aria-pressed="false" data-tab="layanan"' in isi


KAIT_SKRIP = ("data-kosong", "data-tampil-semua", "data-cari-tombol", "data-cari-hapus", "data-ubah-baris",
                "data-daftar-ubah", "data-bar-teks", "data-info")


def test_skrip_memakai_kait_yang_dirender_markup():
    markup = _tabel()
    for kait in KAIT_SKRIP:
        assert kait in markup and kait in ui.SKRIP_KONFIRMASI_SAKELAR, kait
