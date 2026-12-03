"""Mutation guard Catatan akhir paket (P6a): melewati cek "murid guru ini" harus membuat tes 404 guru lain merah.

Tes terarah pada salinan source terisolasi (lihat `harian_mutasi_kit`). Merah karena ImportError/SyntaxError tidak sah.
"""
from pathlib import Path

from harian_mutasi_kit import uji_mutasi

TES = "test_sisa_mockup_admin_http.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES)


def test_guard_murid_guru_ini_merah_saat_dilewati(tmp_path):
    # Mutan: kepemilikan dihitung dari guru penempatan order, bukan dari principal sesi.
    uji_mutasi(tmp_path, "guru_catatan_akhir_http.py", [(
        "murid_baca.murid_milik(kon, principal.id_akun, order_id, kini)",
        'murid_baca.murid_milik(kon, kon.execute("SELECT guru_id FROM jadwal_penempatan WHERE order_id=?", '
        '(order_id,)).fetchone()[0], order_id, kini)',
    )], TES, "test_catatan_akhir_v2_guru_lain_404_identik", SALIN_TES)


def test_pratinjau_catatan_merah_saat_pratinjau_bisa_menulis(tmp_path):
    # Mutan: pratinjau guru membuka DB belajar tulis dan menilai cek ulang; tes baca-saja harus merah.
    uji_mutasi(tmp_path, "guru_catatan_akhir_http.py", [
        ("    with closing(murid_baca._belajar_ro()) as kon:\n", "    with database.buka() as kon:\n"),
        ("    if _order_cek_terbaru(kon, siswa_id) != order_id:\n",
         "    cek_ulang.selesaikan_jika_siap(kon, siswa_id)\n    if _order_cek_terbaru(kon, siswa_id) != order_id:\n"),
    ], TES, "test_catatan_akhir_v2_get_tanpa_tulis_dan_tanpa_menilai", SALIN_TES)


def test_pratinjau_catatan_merah_saat_laporan_paket_lain_lolos(tmp_path):
    # Mutan: palang "cek ulang milik order ini" dilewati; laporan paket lain (guru lain) jadi tampil, tes harus merah.
    uji_mutasi(tmp_path, "guru_catatan_akhir_http.py", [
        ("    if _order_cek_terbaru(kon, siswa_id) != order_id:\n", "    if False:\n"),
    ], TES, "test_catatan_akhir_v2_laporan_paket_lain_tidak_tampil", SALIN_TES)
