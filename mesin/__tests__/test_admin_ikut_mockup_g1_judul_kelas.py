"""Judul form Ubah kelas sekolah di halaman tinjau (G1 BUG, 9 Des 2026): hilang sejak b3386dc7, dipulihkan hanya di sana.

Data SINTETIS. Murni render; tanpa DB dan tanpa I/O.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pages as ap  # noqa: E402

JUDUL = "<h2>Ubah kelas sekolah</h2>"


def _form():
    return ap.form_kelas_sekolah(SimpleNamespace(siswa=SimpleNamespace(revisi_profil=2, kelas_sekolah=4)), "c", "t")


def test_form_kelas_sekolah_di_tinjau_mendapat_judul():
    isi = ap._judul_tindakan_kelas(_form())
    assert isi.startswith('<section class="admin-kartu admin-form-tindakan admin-form-pendek">' + JUDUL)
    assert 'name="kelas_sekolah"' in isi and isi.endswith("</section>")


def test_tindakan_lain_tidak_diberi_judul_kelas():
    tautan = '<p class="admin-aksi-baca"><a href="/admin/tinjau?aksi=student_school_grade_update&amp;id=7">Ubah</a></p>'
    assert ap._judul_tindakan_kelas(tautan) == tautan
    assert JUDUL not in ap._judul_tindakan_kelas("")
