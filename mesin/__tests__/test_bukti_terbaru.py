"""Bukti terbaru tampil besar di atas tabel bukti di tiga halaman verifikasi (data sintetis).

Regresi audit admin 2 Des 2026: di lebar HP kolom Pratinjau ada di bagian tabel yang harus digeser, sehingga admin
bisa melihat tombol Setujui tanpa melihat buktinya. Kartu "Bukti terbaru" harus muncul SEBELUM tabel geser.
"""
import admin_verifikasi_pages as vp
import harian_langganan_admin_pages as harian_ui
import kelas_admin_pages as kelas_ui
import paket_belajar_katalog as k

KARTU = 'class="admin-kartu admin-bukti-utama"'
# S1: tabel bukti bawah dibuang (dobel dengan kolom bukti); patokan urutan sekarang kolom keputusan.
TABEL = 'class="admin-kartu admin-keputusan-bukti"'


def _sebelum_tabel(html: str) -> bool:
    return KARTU in html and html.index(KARTU) < html.index(TABEL)


def _bukti_map(id_, mime="image/jpeg", keadaan="menunggu", diunggah="2026-12-01T12:00:00"):
    return {"id": id_, "diunggah": diunggah, "mime": mime, "ukuran": 2048, "keadaan": keadaan}


def _peta(bukti):
    return {"order_id": "ord_" + "0" * 32, "akun": "akun_sintetis", "status": "menunggu_verifikasi",
            "dibuat": "2026-12-01T09:00:00", "nominal": 49_001, "bukti": bukti, "keputusan": []}


def _harian(bukti):
    return {"order_id": "hor_" + "0" * 32, "paket": "Bulanan", "nominal": 39_001, "siswa_id": 3,
            "status": "menunggu_verifikasi", "bukti": bukti, "keputusan": []}


def _kelas_args():
    r = k.hitung_rincian(k.KODE_PRIVATE, potongan_deposit=0)
    item = k.ItemAntrean("kls_" + "b" * 32, 7, k.KODE_PRIVATE, r.nominal + 427, "2026-12-01T03:00:00")
    tagihan = k.TagihanKelas(item.order_id, k.KODE_PRIVATE, r, 427, r.nominal + 427, k.STATUS_MENUNGGU,
                             "2026-12-04T03:00:00", 1, None)
    return item, tagihan


def test_peta_bukti_terbaru_gambar_sebelum_tabel():
    html = vp.halaman(_peta([_bukti_map(4), _bukti_map(9)]), None)
    assert _sebelum_tabel(html)
    kartu = html[html.index(KARTU):html.index(TABEL)]
    assert 'src="/admin/pesanan/bukti?id=9"' in kartu and "id=4" not in kartu


def test_harian_bukti_terbaru_gambar_sebelum_tabel():
    html = harian_ui.halaman_detail(_harian([_bukti_map(11), _bukti_map(12)]), None)
    assert _sebelum_tabel(html)
    kartu = html[html.index(KARTU):html.index(TABEL)]
    assert "/admin/langganan/bukti?id=12" in kartu and "<img" in kartu


def test_kelas_bukti_terbaru_gambar_sebelum_tabel():
    item, tagihan = _kelas_args()
    bukti = [kelas_ui.BuktiView(id="5", waktu="2026-12-01T03:00:00", ukuran=2049, mime="image/png"),
             kelas_ui.BuktiView(id="6", waktu="2026-12-01T05:00:00", ukuran=2049, mime="image/png")]
    html = kelas_ui.halaman_detail(item, tagihan, bukti, None)
    assert _sebelum_tabel(html)
    kartu = html[html.index(KARTU):html.index(TABEL)]
    assert "/admin/kelas/bukti?id=6" in kartu and "<img" in kartu


def test_pdf_tanpa_img_tetap_ada_tautan_buka():
    html = vp.halaman(_peta([_bukti_map(7, mime="application/pdf")]), None)
    kartu = html[html.index(KARTU):html.index(TABEL)]
    assert "<img" not in kartu and "/admin/pesanan/bukti?id=7" in kartu and "PDF" in kartu


def test_tanpa_bukti_atau_semua_dihapus_tidak_ada_kartu():
    assert KARTU not in vp.halaman(_peta([]), None)
    assert KARTU not in harian_ui.halaman_detail(_harian([_bukti_map(3, keadaan="dihapus")]), None)
    item, tagihan = _kelas_args()
    assert KARTU not in kelas_ui.halaman_detail(item, tagihan, [kelas_ui.BuktiView("../x", "2026-12-01T00:00:00", 1, "image/png")], None)
