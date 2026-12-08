"""Halaman admin antrean dan detail Paket Belajar (murni render, data sintetis)."""
import re
from pathlib import Path

import kelas_admin_pages as ui
import paket_belajar_katalog as k

ORDER = "kls_" + "b" * 32
BUKTI_ID = "123"
FORMS = {"setujui": ("csrf-s", "tinjauan-s"), "tolak": ("csrf-t", "tinjauan-t")}
SOROT = '<mark class="admin-digit-unik">427</mark>'


def _item(kode=k.KODE_PRIVATE, total=591_427, siswa=7654321):
    return k.ItemAntrean(ORDER, siswa, kode, total, "2026-11-24T03:00:00")


def _tagihan(status=k.STATUS_MENUNGGU):
    r = k.hitung_rincian(k.KODE_PRIVATE, potongan_deposit=k.RUPIAH_DEPOSIT)
    return k.TagihanKelas(ORDER, k.KODE_PRIVATE, r, 427, r.nominal + 427, status, "2026-11-25T03:00:00", 1, None)


def _bukti(**kw):
    dasar = dict(id=BUKTI_ID, waktu="2026-11-24T03:00:00", ukuran=2049, mime="image/png")
    return ui.BuktiView(**{**dasar, **kw})


def _teks(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_antrean_memuat_paket_nominal_tersorot_dan_tautan_detail():
    html = ui.halaman_antrean([_item(), _item(k.KODE_MINI, 251_427)])
    assert "Private" in html and "Mini Class" in html
    assert "Rp591." + SOROT in html and "Rp251." + SOROT in html
    assert f'href="/admin/kelas/verifikasi?order={ORDER}"' in html


def test_antrean_kosong_dan_pesan_ter_escape():
    html = ui.halaman_antrean([], pesan="<script>x</script>")
    assert "Tidak ada" in _teks(html)
    assert "<script>x" not in html and "&lt;script&gt;" in html


def test_antrean_fallback_nama_anak_dan_detail_tanpa_id_tanpa_peta():
    assert "Anak #7654321" in ui.halaman_antrean([_item()])
    assert "7654321" not in ui.halaman_detail(_item(), _tagihan(), [_bukti()], FORMS)


def test_antrean_menampilkan_nama_anak_terescape_dan_fallback():
    html = ui.halaman_antrean([_item(siswa=48)], nama_anak={48: "Aisyah <b>"})
    assert "Aisyah &lt;b&gt; (#48)" in html and "<b>" not in html
    assert "Anak #49" in ui.halaman_antrean([_item(siswa=49)])


def test_detail_menunggu_punya_form_setujui_tanpa_alasan_dan_tolak_wajib_alasan():
    html = ui.halaman_detail(_item(), _tagihan(), [_bukti()], FORMS)
    setujui = html.split('action="/admin/kelas/setujui"')[1].split("</form>")[0]
    assert 'name="alasan"' not in setujui
    assert 'name="csrf" value="csrf-s"' in setujui and 'name="tinjauan" value="tinjauan-s"' in setujui
    tolak = html.split('action="/admin/kelas/tolak"')[1].split("</form>")[0]
    assert 'name="alasan_kode"' in tolak and 'name="catatan"' in tolak and "required" in tolak
    assert 'value="tinjauan-t"' in tolak and 'name="alasan"' not in tolak
    assert 'name="reauth"' in setujui and 'name="reauth"' in tolak


def test_detail_tanpa_form_bila_bukan_menunggu_atau_tanpa_sesi():
    assert "<form" not in ui.halaman_detail(_item(), _tagihan(k.STATUS_AKTIF), [_bukti()], FORMS)
    html = ui.halaman_detail(_item(), _tagihan(), [_bukti()], None, baca_saja=True)
    assert "<form" not in html and "baca-saja" in html


def test_detail_rincian_nominal_dan_bukti():
    bukti = [_bukti(), _bukti(id="124", mime="application/pdf", ukuran=10)]
    html = ui.halaman_detail(_item(), _tagihan(), bukti, FORMS)
    teks = _teks(html)
    assert "Rp640.000" in teks and "Rp49.000" in teks and "Rp591." + SOROT in html
    # S1: tabel bukti bawah dibuang; bukti terpilih tampil di kolom kiri dengan tab Bukti 1/Bukti 2.
    assert "PDF" in teks and "Bukti 1" in html and "Bukti 2" in html
    assert f"/admin/kelas/bukti?id=124" in html


def test_detail_id_bukti_bukan_hex_tidak_dirender_mentah():
    html = ui.halaman_detail(_item(), _tagihan(), [_bukti(id="../etc<x>")], FORMS)
    assert "../etc" not in html and "<x>" not in html


def test_detail_tanpa_bukti_tidak_pecah():
    assert "Belum ada bukti" in _teks(ui.halaman_detail(_item(), _tagihan(), [], FORMS))


def test_admin_tanpa_kata_terlarang_dan_tanpa_hex():
    html = ui.halaman_antrean([_item()]) + ui.halaman_detail(_item(), _tagihan(), [_bukti()], FORMS)
    for kata in ("malrule", "diagnosis", "kunci"):
        assert kata not in _teks(html).lower()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", Path(ui.__file__).read_text())


def test_rute():
    assert ui.RUTE == "/admin/kelas" and ui.RUTE_SETUJUI == "/admin/kelas/setujui"


def test_id_bukti_hanya_bilangan_bulat_dari_ledger():
    assert f"/admin/kelas/bukti?id={BUKTI_ID}" in ui.halaman_detail(_item(), _tagihan(), [_bukti()], FORMS)
    for salah in ("c" * 32, "12a", "", "-1", "1" * 19):
        html = ui.halaman_detail(_item(), _tagihan(), [_bukti(id=salah)], FORMS)
        assert "/admin/kelas/bukti?id=" not in html, salah


def test_tanpa_konsep_keluarga_di_halaman_admin():
    html = ui.halaman_antrean([_item()]) + ui.halaman_detail(_item(), _tagihan(), [_bukti()], FORMS)
    assert "keluarga" not in html.lower() and "anak kedua" not in html.lower()
    assert not hasattr(ui, "form_keluarga") and not hasattr(ui, "RUTE_KELUARGA")
    assert not hasattr(ui, "AKSI_KELUARGA")


def test_peserta_dan_detail_menampilkan_nama_anak_terescape_dan_fallback():
    import kelas_peserta
    p1 = kelas_peserta.PesertaAktif("kor_" + "1" * 32, 48, k.KODE_MINI, "Mini Class", "2026-12-25T16:59:59", False)
    p2 = kelas_peserta.PesertaAktif("kor_" + "2" * 32, 49, k.KODE_PRIVATE, "Private", "2026-12-25T16:59:59", True)
    html_peserta = ui.blok_peserta([p1, p2], nama_anak={48: "Aisyah <b>"})
    assert "Aisyah &lt;b&gt;</a>" in html_peserta and "(#48)" not in html_peserta
    assert "<b>" not in html_peserta
    assert "Anak #49" in html_peserta

    html_detail = ui.halaman_detail(_item(siswa=48), _tagihan(), [_bukti()], FORMS, nama_anak={48: "Aisyah <b>"})
    assert "Aisyah &lt;b&gt; (#48)" in html_detail
    assert "<b>" not in html_detail
