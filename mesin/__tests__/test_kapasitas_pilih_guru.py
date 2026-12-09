"""Pilih guru Ketersediaan: dropdown dengan kolom cari nama (GET `?guru=<id>`), bukan deretan chip. Data sintetis."""
from __future__ import annotations

import base64
import hashlib
import re
import shutil
import subprocess

import pytest

import admin_kapasitas_pages as halaman
import auth
from admin_pesanan_kit import minta_admin
from kelas_http_kit import AWAL, jam, kidup, kmati, server  # noqa: F401
from test_sisa_mockup_admin_http import KAPASITAS, admin, siap  # noqa: F401

G_ANI = "akun_" + "a" * 32
G_BUDI = "akun_" + "b" * 32
DAFTAR = ((G_ANI, "Ani Lestari"), (G_BUDI, "Budi Santoso"))


def _sel_id(isi):
    return re.search(r'<select id="([^"]+)" name="guru"', isi).group(1)


def _form(isi):
    return isi[isi.index("<form"):isi.index("</form>") + len("</form>")]


def test_pilih_guru_berupa_form_get_ke_halaman_ketersediaan_tanpa_chip():
    isi = halaman._pilih_guru(G_BUDI, DAFTAR)

    assert '<form method="get" action="/admin/jadwal/kapasitas"' in isi
    assert "kap-pilih-guru-butir" not in isi and 'class="chips' not in isi


def test_select_guru_memuat_semua_guru_dan_menandai_yang_dipilih():
    isi = halaman._pilih_guru(G_BUDI, DAFTAR)

    assert '<option value="%s">Ani Lestari</option>' % G_ANI in isi
    assert '<option value="%s" selected>Budi Santoso</option>' % G_BUDI in isi
    assert isi.count(" selected>") == 1
    assert "Pilih guru</option>" not in isi


def test_tanpa_guru_terpilih_pilihan_pertama_pilih_guru_terkunci_dan_terpilih():
    isi = halaman._pilih_guru(None, DAFTAR)

    assert '<option value="" disabled selected>Pilih guru</option>' in isi
    assert '<option value="%s">Ani Lestari</option>' % G_ANI in isi


def test_kolom_cari_tanpa_atribut_name_agar_tidak_terkirim_dan_mengarah_ke_select():
    isi = halaman._pilih_guru(G_BUDI, DAFTAR)
    tag = re.search(r'<input type="search"[^>]*>', isi).group(0)

    assert "name=" not in tag
    assert 'placeholder="Cari nama guru"' in tag
    assert 'aria-controls="%s"' % _sel_id(isi) in tag


def test_label_guru_mengarah_ke_select_dan_tombol_tampilkan_tanpa_name():
    isi = halaman._pilih_guru(G_BUDI, DAFTAR)
    tombol = re.search(r'<button type="submit"[^>]*>Tampilkan</button>', isi).group(0)

    assert '<label for="%s">Guru</label>' % _sel_id(isi) in isi
    assert "name=" not in tombol


def test_form_hanya_punya_satu_kontrol_bernama_guru():
    form = _form(halaman._pilih_guru(G_BUDI, DAFTAR))

    assert re.findall(r'name="([^"]+)"', form) == ["guru"]


def test_daftar_kosong_tidak_menampilkan_pilihan():
    assert halaman._pilih_guru(None, ()) == ""


def test_skrip_pilih_guru_memfilter_nama_dan_mengirim_saat_berubah():
    skrip = halaman.SKRIP_PILIH_GURU

    assert "form[data-pilih-guru]" in skrip and "'change'" in skrip and "requestSubmit" in skrip
    for terlarang in ("fetch", "XMLHttpRequest", "localStorage", "sessionStorage", "WebSocket"):
        assert terlarang not in skrip


@pytest.mark.skipif(shutil.which("node") is None, reason="node tidak ada di PATH")
def test_skrip_pilih_guru_lolos_pemeriksaan_sintaks_node(tmp_path):
    berkas = tmp_path / "skrip.js"
    berkas.write_text(halaman.SKRIP_PILIH_GURU, encoding="utf-8")
    hasil = subprocess.run(["node", "--check", str(berkas)], capture_output=True, text=True, timeout=30)
    assert hasil.returncode == 0, hasil.stderr


def test_halaman_memuat_skrip_pilih_guru_dengan_hash_csp(siap, admin):  # noqa: F811
    kode, isi, tajuk = minta_admin(siap, KAPASITAS + "?minggu=2026-11-23", admin)
    skrip = [s for s in re.findall(r"<script>(.*?)</script>", isi, re.S) if halaman.SKRIP_PILIH_GURU in s]
    digest = base64.b64encode(hashlib.sha256(skrip[0].encode()).digest()).decode() if skrip else ""

    assert kode == 200 and 'data-pilih-guru' in isi
    assert len(skrip) == 1 and "'sha256-" + digest + "'" in tajuk["Content-Security-Policy"]


def test_kueri_guru_menandai_pilihan_terpilih(siap, admin):  # noqa: F811
    guru = auth.cari_akun("guru-b")["id_akun"]
    kode, isi, _tajuk = minta_admin(siap, KAPASITAS + "?guru=" + guru, admin)

    assert kode == 200
    assert '<option value="%s" selected>guru-b</option>' % guru in isi
