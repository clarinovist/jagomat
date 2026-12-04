"""K3: "Jenis dukungan" kartu radio; payload bawaan sama dengan select lama (K)."""

from types import SimpleNamespace

import learning_cycle_ui as lc
from form_serial_kit import nama_kontrol, serialisasi_form

LAMA = ('<label>Jenis dukungan<select name="kode_intervensi" required>'
        '<option value="K">Pelajari konsep</option><option value="H">Periksa hitungan</option>'
        '<option value="B">Baca ulang soal</option><option value="E">Periksa jawaban akhir</option>'
        '<option value="N">Jelaskan cara</option><option value="T">Kenalkan materi</option>'
        '</select></label>')


def test_kartu_radio_jenis_dukungan_payload_sama_dan_wajib():
    baru = lc._JENIS_DUKUNGAN_HTML
    assert serialisasi_form(baru) == serialisasi_form(LAMA) == [("kode_intervensi", "K")]
    assert baru.count(" required") == 6 and baru.count(" checked") == 1
    assert "<legend>Jenis dukungan</legend>" in baru and "<select" not in baru
    assert [v for v, _j, _k in lc._JENIS_DUKUNGAN] == ["K", "H", "B", "E", "N", "T"]


def test_form_ubah_fokus_memuat_kartu_dan_field_lama():
    html = lc._override(SimpleNamespace(tindakan="intervensi", putaran=SimpleNamespace(level="P4")), 7)
    assert lc._JENIS_DUKUNGAN_HTML in html
    assert {"aksi", "template_id", "kode_intervensi", "malrule_id"} <= nama_kontrol(html)
