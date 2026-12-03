"""Tab Semua tugas (T4d-4, mockup): kolom Tugas/Untuk/Dikirim/Tenggat/Status/Nilai + aksi Periksa/Lihat per baris."""
import re

import guru_v2_pages as v2


def _baris(**ubah):
    dasar = {"sesi_id": 11, "nama": "Anak Sintetis", "topik": "Pecahan", "tenggat": "2026-12-04",
             "dikirim": "2026-12-01T09:30:00", "status": "dikirim", "selesai": False, "benar": 0, "total": 5,
             "kesulitan": None}
    dasar.update(ubah)
    return dasar


def _html(semua):
    data = {"semua": semua, "tab": "semua", "antre": [], "saring": "semua", "pesan": ""}
    return v2.tugas(data, menu=[], nama_guru="Guru Sintetis").decode()


def test_kepala_tabel_mengikuti_mockup():
    html = _html([_baris()])
    kepala = re.findall(r"<th>([^<]*)</th>", html.split("<thead>")[1].split("</thead>")[0])
    assert kepala == ["Tugas", "Untuk", "Dikirim", "Tenggat", "Status", "Nilai", ""]


def test_dikirim_dan_tenggat_tampil_sebagai_tanggal_wib():
    html = _html([_baris()])
    assert "1 Des 16.30" in html and "4 Des" in html and "2026-12-04" not in html


def test_aksi_periksa_hanya_untuk_tugas_dikumpulkan_dan_lihat_untuk_dinilai():
    html = _html([_baris(sesi_id=21, status="dikumpulkan", selesai=True, benar=4),
                  _baris(sesi_id=22, status="dinilai", selesai=True, benar=5),
                  _baris(sesi_id=23, status="dikirim"),
                  _baris(sesi_id=24, status="terlambat")])
    assert re.search(r'href="/guru/periksa/21">Periksa<', html)
    assert re.search(r'href="/guru/periksa/22">Lihat<', html)
    assert "/guru/periksa/23" not in html and "/guru/periksa/24" not in html
    assert "4/5" in html and "5/5" in html


def test_tanpa_tenggat_dan_tanpa_tanggal_kirim_jadi_strip():
    html = _html([_baris(tenggat="–", dikirim=None)])
    baris = html.split("<tbody>")[1].split("</tbody>")[0]
    sel = re.findall(r"<td[^>]*>(.*?)</td>", baris)
    assert sel[2] == "–" and sel[3] == "–"


def test_kosong_satu_baris_selebar_tabel():
    assert 'colspan="7"' in _html([])
