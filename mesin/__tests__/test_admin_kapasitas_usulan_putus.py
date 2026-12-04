"""Usulan jadwal tetap di kartu Perlu keputusan: Setujui/Tolak memakai form putus halaman guru (kembali ke peta).

Murni render dengan data sintetis; perilaku putus (token, 303, tulis) diuji di test_admin_jadwal_tetap_http.py.
"""
import admin_jadwal_tetap_pages as tp
import admin_kapasitas_keputusan as keputusan

GURU = "akun_" + "a" * 32
TOKEN = {"setuju": "tok-setuju", "tolak": "tok-tolak"}


def _ubah(dampak, token=TOKEN):
    return {"guru": GURU, "nama": "Guru Contoh", "selisih": "tambah Rabu 15.00–17.00", "mulai": "14 Des",
            "dampak": dampak, "usulan_id": 7, "token": token}


def _kartu(baris):
    return keputusan.kartu({"menunggu": [], "ubah": [baris], "sesi": [], "jumlah": 1})


def test_usulan_tanpa_dampak_punya_setujui_dan_tolak_yang_kembali_ke_peta():
    isi = _kartu(_ubah(""))

    assert 'name="kembali" value="kapasitas"' in isi and 'name="usulan_id" value="7"' in isi
    assert 'name="putusan" value="setuju"' in isi and 'name="putusan" value="tolak"' in isi
    assert 'type="submit" disabled>Setujui' not in isi
    assert 'href="/admin/jadwal/tetap/%s">Tinjau</a>' % GURU in isi


def test_setujui_terkunci_dan_alasan_dampak_tampil_bila_ada_sesi_terdampak():
    isi = _kartu(_ubah("1 sesi terdampak: Private (Kamis 16.30)"))

    assert 'type="submit" disabled>Setujui' in isi
    assert 'name="putusan" value="tolak"' in isi and "1 sesi terdampak: Private (Kamis 16.30)" in isi


def test_setujui_terkunci_saat_dampak_belum_terhitung_dan_memakai_teks_galat():
    isi = _kartu(_ubah(None))

    assert 'type="submit" disabled>Setujui' in isi
    assert tp.COPY_DAMPAK_GALAT in isi


def test_tanpa_token_tidak_ada_form_putus_hanya_tautan_tinjau():
    isi = _kartu(_ubah("", token=None))

    assert 'name="putusan"' not in isi and 'name="usulan_id"' not in isi
    assert "Tinjau" in isi and "Usulan" in isi
