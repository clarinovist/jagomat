"""Stepper tahap pembayaran (K2): tampilan saja, payload sama dengan select lama."""

import pytest

import admin_launch_pages as ui
from form_serial_kit import nama_kontrol, serialisasi_form


def _select_lama(kini):
    opsi = "".join('<option value="%s"%s>%s</option>' % (n, " selected" if n == kini else "", ui.e(ui.LABEL_TAHAP[n]))
                   for n in ui.TAHAP_PEMBAYARAN)
    return '<label>Status tujuan<select name="tahap">%s</select></label>' % opsi


@pytest.mark.parametrize("kini", ui.TAHAP_PEMBAYARAN)
def test_payload_bawaan_stepper_sama_dengan_select_lama(kini):
    baru = ui.stepper_tahap(kini)
    assert serialisasi_form(baru) == serialisasi_form(_select_lama(kini)) == [("tahap", kini)]
    assert baru.count(" checked") == 1 and nama_kontrol(baru) == {"tahap"}


def test_stepper_berurutan_bernomor_menandai_tahap_sekarang_dan_dampak():
    html = ui.stepper_tahap("checkout")
    assert "<legend>Status tujuan</legend>" in html and "pil-stepper" in html
    posisi = [html.index('value="%s"' % n) for n in ui.TAHAP_PEMBAYARAN]
    assert posisi == sorted(posisi)
    assert "3. Buka (sekarang)" in html and html.count("(sekarang)") == 1
    for n in ui.TAHAP_PEMBAYARAN:
        assert ui.e(ui.DAMPAK_TAHAP[n]) in html
