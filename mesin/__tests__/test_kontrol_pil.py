"""Kontrak komponen pil/kartu radio dan helper serialisasi form."""

import design_tokens as T
from admin_style import GAYA_ADMIN
from form_serial_kit import nama_kontrol, serialisasi_form
from form_style import GAYA_PIL
from kontrol_pil import kartu_radio, pil
from style_stitch import GAYA_STITCH
from teacher_style import GAYA_GURU

OPSI = [("isian", "Isian"), ("pg", "Pilihan ganda")]


def test_pil_satu_checked_sesuai_terpilih_dan_payload_sama_dengan_select():
    lama = ('<select name="format_jawaban"><option value="isian">Isian</option>'
            '<option value="pg" selected>Pilihan ganda</option></select>')
    baru = pil("format_jawaban", OPSI, "pg", legend="Format jawaban")
    assert baru.count(" checked") == 1
    assert serialisasi_form(baru) == serialisasi_form(lama) == [("format_jawaban", "pg")]


def test_pil_tanpa_terpilih_mencentang_opsi_pertama_seperti_select():
    lama = '<select name="x"><option value="isian">I</option><option value="pg">P</option></select>'
    for terpilih in (None, "tidak-ada"):
        baru = pil("x", OPSI, terpilih, legend="X")
        assert baru.count(" checked") == 1
        assert serialisasi_form(baru) == serialisasi_form(lama) == [("x", "isian")]


def test_pil_tanpa_pilihan_awal_tidak_mengirim_field():
    html = pil("x", OPSI, legend="X", required=True, tanpa_pilihan_awal=True)
    assert "checked" not in html
    assert serialisasi_form(html) == []
    assert html.count(" required") == 2


def test_pil_memakai_fieldset_legend_dan_atribut_form():
    html = pil("kat", OPSI, "isian", legend="Kategori", form="saring")
    assert html.startswith('<fieldset class="pil-grup">')
    assert "<legend>Kategori</legend>" in html
    assert html.count('form="saring"') == 2
    assert serialisasi_form(html, "saring") == [("kat", "isian")]
    assert serialisasi_form(html, "lain") == []


def test_pil_escape_nilai_label_dan_legend():
    html = pil('n"a', [('"><b>', "<i>x</i>")], legend="<s>L</s>")
    assert '"><b>' not in html
    assert "<i>x</i>" not in html and "<s>L</s>" not in html
    assert 'value="&quot;&gt;&lt;b&gt;"' in html


def test_pil_disabled_tidak_dikirim_dan_legend_tersembunyi():
    html = pil("s", OPSI, "pg", legend="S", disabled=True, legend_tersembunyi=True)
    assert html.count(" disabled") == 2
    assert serialisasi_form(html) == []
    assert '<legend class="sr-only-pil">' in html


def test_kartu_radio_berjudul_dan_keterangan():
    html = kartu_radio("jenis", [("K", "Konsep", "Ulang dasar"), ("H", "Hitung", "")],
                       "K", legend="Jenis dukungan", required=True)
    assert 'class="pil-grup kartu-radio-grup"' in html
    assert '<span class="kartu-radio-judul">Konsep</span><small>Ulang dasar</small>' in html
    assert '<span class="kartu-radio-judul">Hitung</span></span>' in html
    assert "<b>" not in html  # judul bukan <b>: probe XSS halaman admin mencari tag mentah
    assert serialisasi_form(html) == [("jenis", "K")]
    assert nama_kontrol(html) == {"jenis"}


def test_serialisasi_placeholder_disabled_selected_tidak_dikirim():
    html = ('<select name="alasan" required><option value="" disabled selected>Pilih</option>'
            '<option value="a">A</option></select>')
    assert serialisasi_form(html) == []
    lewati = '<select name="s"><option value="x" disabled>X</option><option value="y">Y</option></select>'
    assert serialisasi_form(lewati) == [("s", "y")]


def test_serialisasi_select_tanpa_selected_memakai_opsi_pertama_dan_hidden():
    html = ('<input type="hidden" name="t" value="1"><select name="s">'
            '<option value="a">A</option><option value="b">B</option></select>'
            '<select name="d" disabled><option value="z">Z</option></select>'
            '<textarea name="c">hai</textarea><button type="submit" name="k">x</button>')
    assert serialisasi_form(html) == [("t", "1"), ("s", "a"), ("c", "hai")]


def test_gaya_pil_ada_di_semua_bingkai_dan_tanpa_hex_lokal():
    for gaya in (GAYA_ADMIN, GAYA_STITCH, GAYA_GURU):
        assert ".pil > input:checked + .pil-isi" in gaya
    assert f"min-height: {T.TARGET_SENTUH}" in GAYA_PIL
    assert "forced-colors" in GAYA_PIL
    assert "focus-visible" in GAYA_PIL
    assert "--pil-aktif-latar: var(--admin-aksen)" in GAYA_ADMIN
