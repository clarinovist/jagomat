"""Q3 admin ikut mockup (8 Des 2026): calon guru Private yang belum masuk lembaga tampil sebagai radio mati.

Tampilan saja; validasi server dan daftar calon yang boleh dipilih tidak berubah.
"""
import admin_penempatan_pages as pen


def test_calon_belum_lembaga_tampil_radio_mati_tanpa_nilai_kirim():
    # Arrange
    calon = [
        {"id": "g_ani", "nama": "Guru Contoh Ani", "kelas": "Kelas 1–6", "kosong_menit": 240, "jam": []},
        {"id": "g_citra", "nama": "Guru Contoh Citra", "kelas": "Kelas 1–3", "kosong_menit": 0,
         "belum_lembaga": True},
    ]

    # Act
    isi = pen._pilih_guru_kunci(calon)

    # Assert
    assert 'value="g_citra"' not in isi
    assert '<input type="radio" name="guru_id" disabled>' in isi
    assert "<b>Guru Contoh Citra</b> · belum masuk lembaga" in isi
    assert 'value="g_ani"' in isi
