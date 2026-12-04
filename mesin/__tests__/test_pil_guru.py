"""Pil dan kartu radio pengganti select pendek: payload form tetap sama.

Konstanta LAMA_* adalah markup select dari HEAD untuk input sintetis yang sama,
disalin dari hasil render sebelum diganti. Jangan dihasilkan ulang dari kode yang
sudah diedit. Payload yang dikirim browser (serialisasi_form) harus identik
dengan select lama, dan tepat satu opsi tercentang per grup.
"""
import re
from types import SimpleNamespace

import pytest

import choice_pages
import guru_diagnosis_pages
import guru_sesi_aturan as aturan
import profile_history
import profile_workspace
import review_pages
import review_store
import skill_pilot_ui
from form_serial_kit import serialisasi_form

# select jumlah_soal di _pilih_jumlah (HEAD)
LAMA_GURU_JUMLAH = (
    "<label>Jumlah soal<select name=\"jumlah_soal\">"
    "<option value=\"5\">5</option>"
    "<option value=\"8\">8</option>"
    "<option value=\"10\" selected>10</option>"
    "<option value=\"15\">15</option>"
    "<option value=\"20\">20</option>"
    "<option value=\"30\">30</option>"
    "</select>"
    "</label>"
)

# select durasi_menit di _pilih_waktu (HEAD)
LAMA_GURU_WAKTU = (
    "<label>Waktu<select name=\"durasi_menit\">"
    "<option value=\"\" selected>Tanpa batas waktu</option>"
    "<option value=\"20\">20 menit untuk satu sesi</option>"
    "</select>"
    "</label>"
)

# kontrol_format("manual", "isian") (HEAD)
LAMA_CHOICE_ISIAN = (
    "<div class=\"strip-kolom\">"
    "<label for=\"manual-format\">Format jawaban</label>"
    "<select id=\"manual-format\" name=\"format_jawaban\" class=\"st-input\">"
    "<option value=\"isian\" selected>Isian</option>"
    "<option value=\"pilihan_ganda\">Pilihan ganda (3–5 opsi)</option>"
    "</select>"
    "<small>Pilihan ganda untuk latihan manual, belum menjadi bukti penguasaan.</small>"
    "</div>"
)

# kontrol_format("manual", "pilihan_ganda") (HEAD)
LAMA_CHOICE_PG = (
    "<div class=\"strip-kolom\">"
    "<label for=\"manual-format\">Format jawaban</label>"
    "<select id=\"manual-format\" name=\"format_jawaban\" class=\"st-input\">"
    "<option value=\"isian\">Isian</option>"
    "<option value=\"pilihan_ganda\" selected>Pilihan ganda (3–5 opsi)</option>"
    "</select>"
    "<small>Pilihan ganda untuk latihan manual, belum menjadi bukti penguasaan.</small>"
    "</div>"
)

# kontrol_format("manual", "bogus") (HEAD)
LAMA_CHOICE_BOGUS = (
    "<div class=\"strip-kolom\">"
    "<label for=\"manual-format\">Format jawaban</label>"
    "<select id=\"manual-format\" name=\"format_jawaban\" class=\"st-input\">"
    "<option value=\"isian\">Isian</option>"
    "<option value=\"pilihan_ganda\">Pilihan ganda (3–5 opsi)</option>"
    "</select>"
    "<small>Pilihan ganda untuk latihan manual, belum menjadi bukti penguasaan.</small>"
    "</div>"
)

# select representasi di form_mulai (HEAD)
LAMA_SKILL_PENYAJIAN = (
    "<label>Penyajian<select name=\"representasi\" required>"
    "<option value=\"teks-v1\">Soal cerita</option>"
    "<option value=\"geometri_datar-v1\">Diagram</option>"
    "</select>"
    "</label>"
)

# select provenance_11, provenance kosong (HEAD)
LAMA_REVIEW_KOSONG = (
    "<label class=\"koreksi-label-st\" for=\"provenance-11\">Dari mana penjelasan atau koreksi ini</label>\n<select class=\"koreksi-select-st\" name=\"provenance_11\" id=\"provenance-11\">"
    "<option value=\"\" selected>Belum dicatat</option>"
    "<option value=\"penjelasan_asli\">Anak menjelaskan pekerjaannya sendiri, tanpa bantuan</option>"
    "<option value=\"koreksi_transkripsi\">Koreksi salinan: yang diketik tidak sama dengan tulisan anak</option>"
    "<option value=\"setelah_bantuan\">Hasil setelah diberi petunjuk atau contoh</option>"
    "</select>"
)

# select provenance_11, koreksi_transkripsi terpilih (HEAD)
LAMA_REVIEW_KOREKSI = (
    "<label class=\"koreksi-label-st\" for=\"provenance-11\">Dari mana penjelasan atau koreksi ini</label>\n<select class=\"koreksi-select-st\" name=\"provenance_11\" id=\"provenance-11\">"
    "<option value=\"\">Belum dicatat</option>"
    "<option value=\"penjelasan_asli\">Anak menjelaskan pekerjaannya sendiri, tanpa bantuan</option>"
    "<option value=\"koreksi_transkripsi\" selected>Koreksi salinan: yang diketik tidak sama dengan tulisan anak</option>"
    "<option value=\"setelah_bantuan\">Hasil setelah diberi petunjuk atau contoh</option>"
    "</select>"
)

# select provenance_11, nilai tak dikenal (HEAD)
LAMA_REVIEW_BOGUS = (
    "<label class=\"koreksi-label-st\" for=\"provenance-11\">Dari mana penjelasan atau koreksi ini</label>\n<select class=\"koreksi-select-st\" name=\"provenance_11\" id=\"provenance-11\">"
    "<option value=\"\">Belum dicatat</option>"
    "<option value=\"penjelasan_asli\">Anak menjelaskan pekerjaannya sendiri, tanpa bantuan</option>"
    "<option value=\"koreksi_transkripsi\">Koreksi salinan: yang diketik tidak sama dengan tulisan anak</option>"
    "<option value=\"setelah_bantuan\">Hasil setelah diberi petunjuk atau contoh</option>"
    "</select>"
)

# select jenis di riwayat, terpandu terpilih (HEAD)
LAMA_PROFILE_TERPANDU = (
    "<label>Jenis<select name=\"jenis\">"
    "<option value=\"semua\">Semua jenis</option>"
    "<option value=\"bebas\">Latihan bebas</option>"
    "<option value=\"terpandu\" selected>Rencana terpandu</option>"
    "</select>"
    "</label>"
)

# select jenis di riwayat, nilai tak dikenal (HEAD)
LAMA_PROFILE_BOGUS = (
    "<label>Jenis<select name=\"jenis\">"
    "<option value=\"semua\">Semua jenis</option>"
    "<option value=\"bebas\">Latihan bebas</option>"
    "<option value=\"terpandu\">Rencana terpandu</option>"
    "</select>"
    "</label>"
)


def _label_opsi(lama):
    return re.findall(r"<option[^>]*>([^<]*)</option>", lama)


def _label_terlihat(baru, lama):
    """Teks opsi lama tetap tampil persis di komponen baru (invariant teks)."""
    return all(f">{label}<" in baru for label in _label_opsi(lama))


def test_jumlah_soal_pil_payload_sama_dengan_select_lama():
    # Act
    baru = guru_diagnosis_pages._pilih_jumlah()

    # Assert
    assert serialisasi_form(baru) == serialisasi_form(LAMA_GURU_JUMLAH) == [("jumlah_soal", "10")]
    assert "<select" not in baru
    assert "<legend>Jumlah soal</legend>" in baru
    assert baru.count('name="jumlah_soal"') == len(aturan.JUMLAH_PILIHAN)
    assert baru.count(" checked") == 1
    assert _label_terlihat(baru, LAMA_GURU_JUMLAH)


def test_waktu_pil_payload_tanpa_batas_sama_dengan_select_lama():
    # Act
    baru = guru_diagnosis_pages._pilih_waktu()

    # Assert
    assert serialisasi_form(baru) == serialisasi_form(LAMA_GURU_WAKTU) == [("durasi_menit", "")]
    assert "<select" not in baru
    assert "<legend>Waktu</legend>" in baru
    assert baru.count('name="durasi_menit"') == 2
    assert baru.count(" checked") == 1
    assert _label_terlihat(baru, LAMA_GURU_WAKTU)


@pytest.mark.parametrize("nilai, lama, harap", [
    ("isian", LAMA_CHOICE_ISIAN, [("format_jawaban", "isian")]),
    ("pilihan_ganda", LAMA_CHOICE_PG, [("format_jawaban", "pilihan_ganda")]),
    ("bogus", LAMA_CHOICE_BOGUS, [("format_jawaban", "isian")]),
], ids=["isian", "pilihan-ganda", "nilai-tak-dikenal"])
def test_format_jawaban_pil_payload_sama_dengan_select_lama(nilai, lama, harap):
    # Act
    baru = choice_pages.kontrol_format("manual", nilai)

    # Assert
    assert serialisasi_form(baru) == serialisasi_form(lama) == harap
    assert "<select" not in baru
    assert "<legend>Format jawaban</legend>" in baru
    assert baru.startswith('<div class="strip-kolom"')
    assert "<small>Pilihan ganda untuk latihan manual" in baru
    assert baru.count('name="format_jawaban"') == 2
    assert baru.count(" checked") == 1
    assert _label_terlihat(baru, lama)


def test_representasi_pil_wajib_payload_sama_dengan_select_lama():
    # Act
    halaman = skill_pilot_ui.form_mulai(7, "v1")

    # Assert
    payload = [p for p in serialisasi_form(halaman) if p[0] == "representasi"]
    assert payload == serialisasi_form(LAMA_SKILL_PENYAJIAN) == [("representasi", "teks-v1")]
    assert '<select name="representasi"' not in halaman
    radio = re.findall(r'<input type="radio" name="representasi"[^>]*>', halaman)
    assert len(radio) == 2 and all(" required" in r for r in radio)
    assert "<legend>Penyajian</legend>" in halaman
    assert _label_terlihat(halaman, LAMA_SKILL_PENYAJIAN)


def test_representasi_tidak_menyentuh_select_tuntutan_dan_profil():
    # Act
    halaman = skill_pilot_ui.form_mulai(7, "v1")

    # Assert
    assert '<select name="tuntutan" required>' in halaman
    assert '<select name="profil" required>' in halaman


@pytest.mark.parametrize("provenance, lama, harap", [
    ("", LAMA_REVIEW_KOSONG, ""),
    ("koreksi_transkripsi", LAMA_REVIEW_KOREKSI, "koreksi_transkripsi"),
    ("bogus", LAMA_REVIEW_BOGUS, ""),
], ids=["kosong", "koreksi-terpilih", "nilai-tak-dikenal"])
def test_provenance_kartu_payload_sama_dengan_select_lama(monkeypatch, provenance, lama, harap):
    # Arrange
    monkeypatch.setattr(review_store, "tanda", lambda kon, sid: "TANDA")

    # Act
    html = review_pages.kontrol(None, 11, {}, SimpleNamespace(provenance=provenance))

    # Assert
    payload = [p for p in serialisasi_form(html) if p[0] == "provenance_11"]
    assert payload == serialisasi_form(lama) == [("provenance_11", harap)]
    assert '<select class="koreksi-select-st"' not in html
    assert "<legend>Dari mana penjelasan atau koreksi ini</legend>" in html
    assert html.count('name="provenance_11"') == 4
    assert _label_terlihat(html, lama)


def test_dua_soal_di_satu_halaman_punya_payload_provenance_terpisah(monkeypatch):
    # Arrange
    monkeypatch.setattr(review_store, "tanda", lambda kon, sid: "TANDA")

    # Act
    halaman = (review_pages.kontrol(None, 11, {}, SimpleNamespace(provenance="koreksi_transkripsi"))
               + review_pages.kontrol(None, 12, {}, SimpleNamespace(provenance="setelah_bantuan")))

    # Assert
    payload = [p for p in serialisasi_form(halaman) if p[0].startswith("provenance_")]
    assert payload == [("provenance_11", "koreksi_transkripsi"), ("provenance_12", "setelah_bantuan")]


@pytest.mark.parametrize("jenis, lama, harap", [
    ("terpandu", LAMA_PROFILE_TERPANDU, "terpandu"),
    ("bogus", LAMA_PROFILE_BOGUS, "semua"),
], ids=["rencana-terpandu", "nilai-tak-dikenal"])
def test_filter_jenis_riwayat_payload_sama_dengan_select_lama(jenis, lama, harap):
    # Act
    halaman = profile_workspace.riwayat(
        7, [], 0, profile_history.FilterProfil(jenis=jenis), judul_topik=lambda t: (t, None),
        tanggal=None, badge_tinjauan=lambda r: "", ringkasan_hasil=None, aksi_bagikan=None)

    # Assert
    payload = [p for p in serialisasi_form(halaman) if p[0] == "jenis"]
    assert payload == serialisasi_form(lama) == [("jenis", harap)]
    assert '<select name="jenis">' not in halaman
    assert halaman.count('name="jenis"') == 3
    assert "<legend>Jenis</legend>" in halaman
    assert '<select name="topik">' in halaman
    assert _label_terlihat(halaman, lama)
