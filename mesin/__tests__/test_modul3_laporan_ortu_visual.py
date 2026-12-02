"""Modul 3: SVG sebaris Zero-JS dan allowlist payload laporan orang tua (render murni)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import parent_report_page as halaman  # noqa: E402

ISI_V2_CONTOH = {
    "versi": 2,
    "topik": ["Pola Bilangan"],
    "tahap": {"nomor": 2, "label": "Pelajari", "uraian": "Belajar lewat contoh."},
    "langkah": "Bahas satu contoh bersama.",
    "peta_topik": [{"nama": "Pola Bilangan", "status": "kuat", "label": "Sudah Kuat"}],
    "alur_berpikir": [{"kode": "baca", "langkah": "Baca Soal", "status": "aman", "label": "Sudah lancar"}],
    "kuat": ["Sudah memahami pola naik."],
    "fokus": [],
    "langkah_rumah": "Ajak anak menyebut selisih antar bilangan.",
    "cakupan": "Ringkasan sesi terperiksa guru.",
    "ringkasan_teruskan": "Materi: Pola Bilangan.",
}


def _teks_tampil(markup: str) -> str:
    tanpa_gaya = re.sub(r"<style.*?</style>", "", markup, flags=re.S)
    return re.sub(r"<[^>]+>", " ", tanpa_gaya)


def test_halaman_v2_merender_dua_svg_zero_js_bebas_istilah_terlarang():
    html_bytes = halaman.render_laporan(
        nama="Raka", isi=ISI_V2_CONTOH, catatan="Semangat belajar!", guru="Bu Sari",
        periode=("2026-11-01", "2026-11-30"), diterbitkan="2026-12-01 08:00:00",
        kedaluarsa=1_800_000_000,
    )
    doc = html_bytes.decode("utf-8")
    assert doc.count("<svg") == 2
    assert 'aria-label="Peta kemampuan anak per materi"' in doc
    assert 'aria-label="Peta alur cara berpikir anak"' in doc
    for terlarang in ("<script", "<form", "<a ", "<img", "onclick", "http://", "https://"):
        assert terlarang not in doc, terlarang

    tampil = _teks_tampil(doc)
    for pola in (r"malrule", r"miskonsepsi", r"diagnos", r"kunci", r"/sesi/", r"\bP[3-6]\b",
                 r"Variasi ", r"benar\s*/", r"%", r"#\d", r"\b[BKHETN]\b(?=\s*[:=])"):
        assert not re.search(pola, tampil, re.I if pola != r"\bP[3-6]\b" else 0), pola

    # Urutan heading klasik tetap terjaga.
    urutan = [tampil.index(x) for x in ("Catatan guru", "Langkah berikutnya", "Tahap belajar sekarang", "Yang dilatih")]
    assert urutan == sorted(urutan)


def test_mutasi_status_tak_dikenal_dan_payload_kotor_diabaikan():
    """Negatif/mutasi: status asing di SVG atau kunci rahasia di payload ditolak allowlist."""
    dasar = ISI_V2_CONTOH
    kotor = dict(
        dasar,
        peta_topik=dasar["peta_topik"] + [{"nama": "<script>x</script>", "status": "hacked_status", "label": "BOBOL"}],
        kunci="KUNCI_BOCOR",
        malrule_id="MALRULE_BOCOR",
        skor=100,
    )
    hasil_dasar = halaman.render_laporan(
        nama="Tari", isi=dasar, catatan="", guru="Pak Budi",
        periode=("2026-11-01", "2026-11-15"), diterbitkan="2026-11-16 08:00:00",
        kedaluarsa=1_800_000_000,
    )
    hasil_kotor = halaman.render_laporan(
        nama="Tari", isi=kotor, catatan="", guru="Pak Budi",
        periode=("2026-11-01", "2026-11-15"), diterbitkan="2026-11-16 08:00:00",
        kedaluarsa=1_800_000_000,
    )
    assert hasil_dasar == hasil_kotor
    assert b"BOBOL" not in hasil_kotor and b"KUNCI_BOCOR" not in hasil_kotor
