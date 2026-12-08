"""Q3 admin ikut mockup (8 Des 2026): kelas sekolah sebaris (select + Simpan) di kartu Ringkasan anak.

Field POST tidak berubah (csrf, tinjauan, aksi, revisi_profil, kelas_sekolah, reauth). Pemeriksaan sandi dan tinjauan
tetap di server dan diuji di test_school_profile_admin.py.
"""
import re
from types import SimpleNamespace

import admin_pages as ap

CSRF = "csrf-sintetis"
TINJAUAN = "tinjauan-sintetis"


def _data(kelas=4, revisi=2):
    return SimpleNamespace(siswa=SimpleNamespace(revisi_profil=revisi, kelas_sekolah=kelas))


def test_form_kelas_sekolah_sebaris_tanpa_bagian_terpisah():
    # Arrange / Act
    isi = ap.form_kelas_sekolah(_data(), CSRF, TINJAUAN)

    # Assert
    assert isi.startswith('<form method="post" action="/admin/siswa" class="admin-form-baris">')
    assert "<section" not in isi and "<h2" not in isi


def test_form_kelas_sekolah_mempertahankan_field_post():
    # Arrange / Act
    isi = ap.form_kelas_sekolah(_data(), CSRF, TINJAUAN)

    # Assert
    assert re.findall(r'name="(\w+)"', isi) == [
        "csrf", "tinjauan", "aksi", "revisi_profil", "kelas_sekolah", "reauth"]
    assert 'value="student_school_grade_update"' in isi and 'value="2"' in isi


def test_form_kelas_sekolah_memilih_kelas_yang_tersimpan():
    # Arrange / Act
    isi = ap.form_kelas_sekolah(_data(kelas=4), CSRF, TINJAUAN)

    # Assert
    assert re.search(r'value="4"[^>]*selected', isi)


def test_form_kelas_sekolah_memberi_nama_aksesibel_dan_sandi_wajib():
    # Arrange / Act
    isi = ap.form_kelas_sekolah(_data(), CSRF, TINJAUAN)

    # Assert
    assert 'aria-label="Kelas sekolah"' in isi
    assert 'name="reauth" required' in isi
