"""Tab bukti halaman Periksa bukti memakai tab sungguhan (role=tablist/tab) dengan bukti terbaru di kiri."""
from types import SimpleNamespace

import admin_verifikasi_pages as V


def test_tab_bukti_memakai_role_tab_dan_bukti_terbaru_di_kiri():
    lama = SimpleNamespace(id=1, keadaan="diputuskan")
    baru = SimpleNamespace(id=2, keadaan="baru")
    isi = V._tab_bukti([lama, baru], baru, "ord_1", "/admin/pesanan/verifikasi", False)
    assert 'role="tablist"' in isi and isi.count('role="tab"') == 2
    assert 'aria-selected="true"' in isi and 'aria-current="page"' in isi
    assert isi.index("bukti=2") < isi.index("bukti=1")
    assert "Bukti 2 · baru" in isi and "Bukti 1 · ditolak" in isi


def test_tab_bukti_kosong_bila_hanya_satu_bukti():
    satu = SimpleNamespace(id=2, keadaan="baru")
    assert V._tab_bukti([satu], satu, "ord_1", "/admin/pesanan/verifikasi", False) == ""
