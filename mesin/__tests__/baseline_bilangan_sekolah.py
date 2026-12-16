"""Baseline perilaku SEBELUM topik bilangan-sekolah ada (fa03734, flag tak ada).

Nilai beku di bawah direkam dari pohon yang belum diubah dengan skrip yang
mengukur hal yang sama lewat jalur kode yang sama (komposisi Campuran, pemilih
siklus, katalog Pendamping, katalog target mastery).
Sejak 15 Des 2026 bilangan-dasar lengkap, bilangan-sekolah, dan matematika-awal
selalu tersedia (sakelarnya pensiun). Semua kunci tetap harus sama persis: topik
baru hanya boleh menambah daftar Latihan manual, dan lima jenis bilangan-dasar
di penawaran Pendamping. Kalau salah satu berubah: cari penyebabnya, jangan
perbarui angkanya.

Cara menurunkan sidik: JSON kanonik (urut kunci, separator rapat, tanpa escape
non-ASCII) lalu 20 hex pertama SHA-256.
"""
from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace

SIDIK_BASELINE = {
    "campuran_komposisi": "c23df069c56127270ca6",
    "campuran_writer": "c23df069c56127270ca6",
    "campuran_templates": "af2e0863f001b153b99a",
    "katalog_penawaran_tanpa_dasar": "af2e0863f001b153b99a",  # direkam saat bilangan-dasar belum ditawarkan
    "katalog_target": "ff0d46793b3634a8a29e",
    "lintas_topik": "daa3ca1701bcbeb6abdc",
    "lintas_topik_40": "f1837d6c7e62c8384cfd",
    # 4 Des 2026 (K3): "Jenis dukungan" select -> kartu radio (5b232cdfe19b16616717 -> 6f99e5cb43be2b84942c).
    # 16 Des 2026 (persetujuan pemilik): label nama soal di template_labels.py diperjelas oleh 3a19b8c9
    # (Berpapasan -> Dua kendaraan berpapasan; 20 label <option> P3-P6). Dibuktikan tanpa kebocoran topik manual.
    "override_html": "f99d5fa8d1f8a1ef9ee7",
    "pemilih_pemetaan_html": "ac8c5431c77d1c3b0c35",
}
# Daftar Latihan manual sebelum topik dasar, bilangan-sekolah, matematika-awal, dan cek-blueprint ditawarkan.
DAFTAR_LATIHAN_BASELINE = [
    "aritmatika-lanjut", "aritmetika-dasar", "berhitung-sekolah", "campuran",
    "geometri-datar", "geometri-ruang", "kombinatorik", "logika", "pengukuran",
    "pola-bilangan", "statistika", "teori-bilangan",
]
# Registri pembaca tanpa bilangan-sekolah dan semua topik sesudahnya.
SIDIK_REGISTRI_SEBELUM_BILANGAN_SEKOLAH = "84403c14c5da72645600"


def sidik(nilai) -> str:
    teks = json.dumps(nilai, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()[:20]


def ukur() -> dict:
    """Nilai mentah per kunci baseline, dihitung dari kode yang berjalan."""
    import assistant_catalog
    import learning_cycle_ui
    import learning_sessions
    import mastery_catalog
    import question_variants_ui
    import topics
    from templates import LEVEL, LEVEL_TINGKAT

    campuran = topics.ambil("campuran")
    dasar = topics.ambil("bilangan-dasar").templates
    return {
        "campuran_komposisi": {l: list(v) for l, v in campuran.komposisi.items()},
        "campuran_writer": {l: list(v) for l, v in (campuran.komposisi_writer or {}).items()},
        "campuran_templates": sorted(campuran.templates),
        "katalog_penawaran_tanpa_dasar": [
            t.id for t in assistant_catalog.buat_katalog(untuk_penawaran=True).template if t.id not in dasar],
        "katalog_target": {
            l: [t.id for t in mastery_catalog.katalog_target(l)] for l in LEVEL},
        "lintas_topik": {
            l: learning_sessions._template_lintas_topik(l, 10) for l in LEVEL_TINGKAT},
        "lintas_topik_40": {
            l: learning_sessions._template_lintas_topik(l, 40) for l in LEVEL_TINGKAT},
        "override_html": {
            l: learning_cycle_ui._override(
                SimpleNamespace(tindakan="intervensi", putaran=SimpleNamespace(level=l)), 7)
            for l in LEVEL_TINGKAT},
        "pemilih_pemetaan_html": question_variants_ui.pemilih_pemetaan("uji"),
    }


def sidik_terukur() -> dict:
    return {k: sidik(v) for k, v in ukur().items()}
