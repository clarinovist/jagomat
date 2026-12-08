"""Tata letak bersama tiga halaman verifikasi bukti (F3), render murni dengan data sintetis.

Yang dikunci: kolom bukti mendahului form keputusan (HP: bukti penuh di atas), nominal dengan tiga digit terakhir
disorot termasuk saat digitnya 0, centang wajib "nominal sama persis" di dalam form Setujui, field form Setujui/Tolak
yang TIDAK berubah (csrf, tinjauan, reauth, alasan), tab bukti lama yang menyembunyikan form, dan tautan "Lanjut ke
bukti berikutnya" yang menunjuk item menunggu lain (bukan dirinya sendiri).
"""
import re

import pytest

import admin_pembayaran_semua as bayar
import admin_verifikasi_http as peta_http
import admin_verifikasi_pages as vp
import harian_langganan_admin_pages as harian_ui
import kelas_admin_pages as kelas_ui
import paket_belajar_katalog as k

ORDER_PETA = "ord_" + "0" * 32
ORDER_HARIAN = "hor_" + "0" * 32
ORDER_KELAS = "kls_" + "b" * 32
SEKARANG = 1_796_176_800.0  # 2 Des 2026 09.00 WIB (epoch detik, untuk umur "menunggu")
FORMS = {"setujui": ("csrf-s", "tinjauan-s"), "tolak": ("csrf-t", "tinjauan-t")}
# Elemen input sandi sama di semua modul; label/keterangan kolom bukti diuji di test_admin_verifikasi_siap.py.
INPUT_SANDI = '<input type="password" name="reauth" required autocomplete="current-password">'
KARTU_BUKTI = 'class="admin-kartu admin-bukti-utama"'


def _teks(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))


def _bukti_map(id_, keadaan="menunggu", mime="image/jpeg"):
    return {"id": id_, "diunggah": "2026-12-01T02:00:00", "mime": mime, "ukuran": 2048, "keadaan": keadaan}


def _peta(nominal=49_007, bukti=None, keputusan=()):
    return {"order_id": ORDER_PETA, "akun": "akun_sintetis", "siswa_id": 48, "status": "menunggu_verifikasi",
            "dibuat": "2026-12-01T01:00:00", "nominal": nominal,
            "bukti": bukti if bukti is not None else [_bukti_map(4), _bukti_map(9)], "keputusan": list(keputusan)}


def _harian(nominal=39_007, bukti=None, keputusan=()):
    return {"order_id": ORDER_HARIAN, "paket": "Bulanan", "nominal": nominal, "siswa_id": 3,
            "status": "menunggu_verifikasi", "bukti": bukti if bukti is not None else [_bukti_map(5), _bukti_map(8)],
            "keputusan": list(keputusan)}


def _kelas(nominal=591_427, status=None, bukti=None):
    r = k.hitung_rincian(k.KODE_PRIVATE, potongan_deposit=0)
    item = k.ItemAntrean(ORDER_KELAS, 7, k.KODE_PRIVATE, nominal, "2026-12-01T03:00:00")
    tagihan = k.TagihanKelas(ORDER_KELAS, k.KODE_PRIVATE, r, 427, nominal, status or k.STATUS_MENUNGGU,
                             "2026-12-04T03:00:00", 1, None)
    daftar = bukti if bukti is not None else [
        kelas_ui.BuktiView("4", "2026-12-01T02:00:00", 2048, "image/png", "diputuskan"),
        kelas_ui.BuktiView("9", "2026-12-01T04:00:00", 2048, "image/png", "menunggu")]
    return item, tagihan, daftar


def _tiga_halaman(nominal=None, bukti_id=None, bukti_berikut=None):
    """[(html, rute setujui, rute tolak, id bukti terbaru)] untuk tiga halaman verifikasi."""
    peta = vp.halaman(_peta(nominal) if nominal else _peta(), FORMS, sekarang=SEKARANG,
                      nama_anak={48: "Aisyah"}, bukti_id=bukti_id, bukti_berikut=bukti_berikut)
    harian = harian_ui.halaman_detail(_harian(nominal) if nominal else _harian(), FORMS, sekarang=SEKARANG,
                                      nama_anak={3: "Bima"}, bukti_id=bukti_id, bukti_berikut=bukti_berikut)
    item, tagihan, daftar = _kelas(nominal) if nominal else _kelas()
    kelas = kelas_ui.halaman_detail(item, tagihan, daftar, FORMS, sekarang=SEKARANG, nama_anak={7: "Citra"},
                                    bukti_id=bukti_id, bukti_berikut=bukti_berikut)
    return [(peta, vp.RUTE_SETUJUI, vp.RUTE_TOLAK, "9"),
            (harian, harian_ui.RUTE_SETUJUI, harian_ui.RUTE_TOLAK, "8"),
            (kelas, kelas_ui.RUTE_SETUJUI, kelas_ui.RUTE_TOLAK, "9")]


# --- urutan kolom ------------------------------------------------------------------------

def test_kolom_bukti_mendahului_form_keputusan_di_tiga_jenis():
    for html, rute_setujui, _tolak, _bukti in _tiga_halaman():
        assert KARTU_BUKTI in html
        assert html.index(KARTU_BUKTI) < html.index('action="%s"' % rute_setujui)


def test_kepala_memuat_anak_umur_dan_jenis_paket():
    peta = vp.halaman(_peta(), FORMS, sekarang=SEKARANG, nama_anak={48: "Aisyah"})
    teks = _teks(peta)
    assert "Periksa bukti · Aisyah (#48)" in teks
    assert "Peta Kemampuan · menunggu" in teks
    assert "admin-remah" not in peta                 # jejak kini dirender di atas <h1> oleh admin_pages
    harian = _teks(harian_ui.halaman_detail(_harian(), FORMS, sekarang=SEKARANG, nama_anak={3: "Bima"}))
    assert "Latihan Harian Bulanan · menunggu" in harian and "Periksa bukti · Bima (#3)" in harian
    kelas = _teks(kelas_ui.halaman_detail(*_kelas(), FORMS, sekarang=SEKARANG, nama_anak={7: "Citra"}))
    assert "Paket Belajar Private · menunggu" in kelas and "Periksa bukti · Citra (#7)" in kelas


def test_chip_lewat_24_jam_hanya_bila_umur_sehari_atau_lebih():
    # Bukti terakhir 1 Des 2026 09.00 WIB; 2 Des 2026 09.00 WIB = tepat 24 jam.
    lewat = vp.halaman(_peta(), FORMS, sekarang=SEKARANG)
    assert vp.COPY_LEWAT in lewat
    baru = vp.halaman(_peta(), FORMS, sekarang=SEKARANG - 23 * 3600)
    assert vp.COPY_LEWAT not in baru


# --- nominal -----------------------------------------------------------------------------

@pytest.mark.parametrize("nominal,awal,ekor", [
    (49_007, "Rp49.", "007"),
    (300_300, "Rp300.", "300"),      # digit terakhir 0 tidak boleh dibuang
    (640_090, "Rp640.", "090"),
])
def test_tiga_digit_terakhir_disorot_tanpa_membuang_nol(nominal, awal, ekor):
    sorot = '%s<mark class="admin-digit-unik">%s</mark>' % (awal, ekor)
    for html, _setujui, _tolak, _bukti in _tiga_halaman(nominal=nominal):
        assert sorot in html
        assert "%s%s" % (awal, ekor) in _teks(html)          # teks utuh tanpa jeda sisipan


# --- form keputusan ----------------------------------------------------------------------

def test_centang_nominal_wajib_di_dalam_form_setujui():
    for html, rute_setujui, _tolak, _bukti in _tiga_halaman():
        form = html.split('action="%s"' % rute_setujui)[1].split("</form>")[0]
        assert '<input type="checkbox" required>' in form
        assert vp.COPY_CEK_NOMINAL in form
        centang = re.search(r'<input type="checkbox"[^>]*>', form).group(0)
        assert "name=" not in centang                        # tidak menambah field kiriman


def test_field_form_setujui_dan_tolak_tidak_berubah():
    """Nama field, action, dan sandi tetap sama dengan pola yang sudah ada (bukan string baru)."""
    for mod, rute_setujui, rute_tolak in ((vp, vp.RUTE_SETUJUI, vp.RUTE_TOLAK),
                                          (harian_ui, harian_ui.RUTE_SETUJUI, harian_ui.RUTE_TOLAK),
                                          (kelas_ui, kelas_ui.RUTE_SETUJUI, kelas_ui.RUTE_TOLAK)):
        setujui = mod._form_setujui(FORMS["setujui"])
        assert setujui.startswith('<form method="post" action="%s"' % rute_setujui)
        assert re.findall(r'name="(\w+)"', setujui) == ["csrf", "tinjauan", "reauth"]
        assert vp._hidden(*FORMS["setujui"]) in setujui and INPUT_SANDI in setujui
        tolak = mod._form_tolak(FORMS["tolak"])
        assert tolak.startswith('<div class="admin-form-tolak"><button' if mod is not kelas_ui else '<details class="admin-form-tolak"><summary>')
        assert 'action="%s"' % rute_tolak in tolak
        # alasan_kode = kartu radio: satu input per alasan, nama field tetap sama.
        assert re.findall(r'name="(\w+)"', tolak) == ["csrf", "tinjauan"] + ["alasan_kode"] * 4 + ["catatan", "reauth"]
        assert vp._hidden(*FORMS["tolak"]) in tolak and INPUT_SANDI in tolak


def test_form_setujui_tetap_memakai_aksi_dan_rute_handler_post():
    assert peta_http._AKSI_POST[vp.RUTE_SETUJUI] == vp.AKSI_SETUJUI
    assert peta_http._AKSI_POST[vp.RUTE_TOLAK] == vp.AKSI_TOLAK


# --- tab bukti lama ----------------------------------------------------------------------

def test_bawaan_bukti_terbaru_dan_tab_bukti_lama_dengan_tautan_get():
    html = vp.halaman(_peta(), FORMS, sekarang=SEKARANG)
    kartu = html[html.index(KARTU_BUKTI):html.index('aria-label="Riwayat keputusan"')]
    assert 'src="%s?id=9"' % vp.RUTE_BUKTI in kartu            # bukti terbaru (bukan yang lama)
    assert "bukti=4" in kartu and "Bukti 1 ·" in kartu and "Bukti 2 ·" in kartu


def test_bukti_lama_menyembunyikan_form_keputusan_dan_menampilkan_catatan_penolakan():
    keputusan = ({"keputusan": "tolak", "alasan": "Nominal kurang", "dibuat": "2026-12-01T03:00:00"},)
    html = vp.halaman(_peta(keputusan=keputusan), FORMS, sekarang=SEKARANG, bukti_id="4")
    assert 'action="%s"' % vp.RUTE_SETUJUI not in html and 'action="%s"' % vp.RUTE_TOLAK not in html
    assert 'src="%s?id=4"' % vp.RUTE_BUKTI in html
    assert "Ditolak 1 Des 2026, 10.00 WIB: Nominal kurang. Hanya untuk dibandingkan." in html
    assert "Bukti 1 · ditolak" in html


def test_bukti_lama_kelas_menampilkan_alasan_tolak_tanpa_form():
    item, tagihan, daftar = _kelas()
    html = kelas_ui.halaman_detail(
        item, tagihan, daftar, FORMS, sekarang=SEKARANG, bukti_id="4",
        alasan_tolak={"alasan": "Nominal kurang", "dibuat": "2026-12-01T03:00:00"})
    assert 'action="%s"' % kelas_ui.RUTE_SETUJUI not in html
    assert "Ditolak 1 Des 2026, 10.00 WIB: Nominal kurang. Hanya untuk dibandingkan." in html
    assert "Bukti 1 · ditolak" in html


def test_bukti_terhapus_tidak_menjadi_bawaan_dan_tanpa_bukti_tanpa_kartu_bukti():
    html = vp.halaman(_peta(bukti=[_bukti_map(4), _bukti_map(9, keadaan="dihapus")]), FORMS, sekarang=SEKARANG)
    kartu = html[html.index(KARTU_BUKTI):html.index('aria-label="Riwayat keputusan"')]
    assert 'src="%s?id=4"' % vp.RUTE_BUKTI in kartu and "id=9" not in kartu
    kosong = vp.halaman(_peta(bukti=[]), FORMS, sekarang=SEKARANG)
    assert KARTU_BUKTI not in kosong and "Belum ada bukti" in _teks(kosong)


def test_setelah_diputuskan_hasil_tampil_tanpa_form():
    peta = vp.halaman(dict(_peta(), status="sudah_dibayar"), FORMS, sekarang=SEKARANG)
    assert vp.COPY_HASIL_SETUJU in peta and "<form" not in peta
    harian = harian_ui.halaman_detail(dict(_harian(), status="ditolak"), FORMS, sekarang=SEKARANG)
    assert vp.COPY_HASIL_TOLAK in harian and "<form" not in harian
    item, tagihan, daftar = _kelas(status=k.STATUS_AKTIF)
    assert vp.COPY_HASIL_SETUJU in kelas_ui.halaman_detail(item, tagihan, daftar, FORMS, sekarang=SEKARANG)


# --- lanjut ke bukti berikutnya ----------------------------------------------------------

def test_tautan_lanjut_dan_keadaan_tidak_ada_bukti_lain():
    for html, _setujui, _tolak, _bukti in _tiga_halaman(
            bukti_berikut=("/admin/kelas/verifikasi?order=%s" % ORDER_KELAS, 2)):
        assert 'href="/admin/kelas/verifikasi?order=%s"' % ORDER_KELAS in html
        assert "Lanjut ke bukti berikutnya (2)" in html
        assert vp.COPY_TIDAK_ADA_LANJUT not in html
    kosong = vp.halaman(_peta(), FORMS, sekarang=SEKARANG)
    assert vp.COPY_TIDAK_ADA_LANJUT in kosong


def test_lanjut_menunjuk_bukti_terlama_lain_bukan_dirinya_sendiri(monkeypatch):
    baris = (bayar.BarisBayar(bayar.JENIS_HARIAN, ORDER_HARIAN, 39_001, bayar.S_MENUNGGU, "2026-12-01T01:00:00"),
             bayar.BarisBayar(bayar.JENIS_PETA, ORDER_PETA, 49_001, bayar.S_MENUNGGU, "2026-12-01T02:00:00"))
    monkeypatch.setattr(bayar, "baca", lambda _path, _kini: (baris, ()))
    assert peta_http.bukti_berikutnya("/tmp/admin-control.db", "2026-12-02T00:00:00", ORDER_HARIAN) == (
        bayar.jalur_verifikasi(bayar.JENIS_PETA, ORDER_PETA), 1)
    assert peta_http.bukti_berikutnya("/tmp/admin-control.db", "2026-12-02T00:00:00", ORDER_PETA) == (
        bayar.jalur_verifikasi(bayar.JENIS_HARIAN, ORDER_HARIAN), 1)
    hanya_satu = baris[:1]
    monkeypatch.setattr(bayar, "baca", lambda _path, _kini: (hanya_satu, ()))
    assert peta_http.bukti_berikutnya("/tmp/admin-control.db", "2026-12-02T00:00:00", ORDER_HARIAN) is None


def test_tautan_detail_tagihan_ke_halaman_kotak_masuk():
    html = vp.halaman(_peta(), FORMS, sekarang=SEKARANG)
    assert 'href="%s?kode=%s"' % (vp.RUTE_TAGIHAN, ORDER_PETA) in html
    assert vp.COPY_DETAIL_TAGIHAN in html


# --- catatan evaluator render F2 (dikerjakan di F3) ---------------------------------------

def test_digit_unik_rapat_tanpa_jeda_horizontal():
    import admin_style
    baris = [b for b in admin_style.GAYA_ADMIN.splitlines() if b.startswith(".admin-digit-unik ")]
    assert len(baris) == 1 and "padding: 0;" in baris[0]


def test_kotak_masuk_menautkan_sakelar_fitur_dan_harga_rekening():
    import admin_pembayaran_pages as kotak
    dasar = dict(jenis=None, status="semua", halaman=1, total=0, hitungan_jenis={}, hitungan_status={},
                 sekarang=SEKARANG, gerbang_terbuka=True)
    kosong = kotak.halaman([], rekening_terisi=False, **dasar)
    assert 'href="/admin/sakelar"' in kosong and "Sakelar fitur" in kosong
    assert 'href="/admin/harga"' in kosong and "Harga &amp; rekening" in kosong
    terisi = kotak.halaman([], rekening_terisi=True, **dasar)
    assert "Sakelar fitur" not in terisi and "Pembayaran dibuka" not in terisi  # normal = tanpa baris meta


# --- bukti PDF: selalu diunduh (keputusan Pemilik 3 Des 2026, opsi A) -------------------------

@pytest.mark.parametrize("mime,unduh,harapan", [
    ("application/pdf", False, "attachment"), ("application/pdf", True, "attachment"),
    ("image/jpeg", False, "inline"), ("image/png", False, "inline"), ("image/jpeg", True, "attachment")])
def test_header_bukti_pdf_selalu_attachment_csp_sandbox_tetap(mime, unduh, harapan):
    tajuk = peta_http._header_bukti(mime, 10, unduh)
    assert tajuk["Content-Disposition"].startswith(harapan + ";")
    assert tajuk["Content-Security-Policy"] == "default-src 'none'; sandbox"


def test_bukti_pdf_di_tiga_halaman_tautan_unduh_tanpa_buka_ukuran_penuh():
    pdf = [_bukti_map(9, mime="application/pdf")]
    peta = vp.halaman(_peta(bukti=pdf), FORMS, sekarang=SEKARANG, nama_anak={48: "Aisyah"})
    harian = harian_ui.halaman_detail(_harian(bukti=[_bukti_map(8, mime="application/pdf")]), FORMS,
                                      sekarang=SEKARANG, nama_anak={3: "Bima"})
    item, tagihan, _ = _kelas()
    kelas = kelas_ui.halaman_detail(item, tagihan, [kelas_ui.BuktiView("9", "2026-12-01T04:00:00", 2048,
                                                                       "application/pdf", "menunggu")],
                                    FORMS, sekarang=SEKARANG, nama_anak={7: "Citra"})
    for html in (peta, harian, kelas):
        assert vp.COPY_BUKTI_PDF in _teks(html)
        assert vp.COPY_UNDUH_PDF in html and "&amp;unduh=1" in html
        assert vp.COPY_BUKA_PENUH not in html
