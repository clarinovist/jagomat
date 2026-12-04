"""Pilihan slot (Fase 3): payload bawaan sama dengan dropdown slot lama."""

import admin_penempatan_pages as pen
import jadwal_private_tawar_pages as tawar
from form_serial_kit import nama_kontrol, serialisasi_form
from kontrol_slot import pilih_slot

SLOT = [{"kode": "1-3-16:00", "label": "Senin & Rabu 16.00", "hampir": False},
        {"kode": "2-4-17:00", "label": "Selasa & Kamis 17.00", "hampir": True}]


def _select_lama(nama):
    opsi = "".join('<option value="%s">%s%s</option>' % (p["kode"], p["label"], " (hampir habis)" if p["hampir"] else "")
                   for p in SLOT)
    return '<select name="%s" required>%s</select>' % (nama, opsi)


def test_slot_bawaan_slot_pertama_seperti_dropdown_required_lama():
    baru = pilih_slot("kode", SLOT, legend="Jam kosong")
    assert serialisasi_form(baru) == serialisasi_form(_select_lama("kode")) == [("kode", "1-3-16:00")]
    assert baru.count(" required") == 2 and baru.count(" checked") == 1
    assert '<span class="pil-tanda">hampir habis</span>' in baru
    assert baru.index("1-3-16:00") < baru.index("2-4-17:00")
    assert "Senin &amp; Rabu 16.00" in baru


def test_slot_kosong_tanpa_form():
    assert pilih_slot("kode", [], legend="Jam kosong") == ""
    assert "<form" not in tawar.form_tawar_minta(7, [], {"csrf": "c", "tinjauan": "t"})
    assert tawar.COPY_MINTA_PENUH in tawar.form_tawar_minta(7, [], {"csrf": "c", "tinjauan": "t"})


def test_form_tawar_minta_kontrak_field_sama():
    isi = tawar.form_tawar_minta(7, SLOT, {"csrf": "c", "tinjauan": "t"})
    assert ("kode", "1-3-16:00") in serialisasi_form(isi)
    assert {"kode", "id"} <= nama_kontrol(isi)
    assert "<legend>Jam kosong</legend>" in isi


def test_penempatan_semua_slot_penuh_menampilkan_pesan_tanpa_form_kunci():
    kasus = {"tanpa_jam": False, "pilihan": [dict(SLOT[0], penuh=True)], "calon": [], "token_kunci": {}}
    isi = pen._form_kunci(kasus)
    assert pen.COPY_SLOT_PENUH in isi and "<form" not in isi
