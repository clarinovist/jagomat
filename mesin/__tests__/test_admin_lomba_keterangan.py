"""Field "Keterangan" event Lomba (tahap D, 4 Des 2026): opsional, maks 80, tidak tampil ke anak.

Validasi di `admin_lomba_store.periksa_isian` (sumber kebenaran); tulis/baca lewat `buat_event`, `ubah_event`,
`ambil_event`, dan bentuk input di `admin_lomba_pages`. DB sintetis di tmp_path lewat monkeypatch `database.BAWAAN`.
"""
import re

import pytest

import admin_lomba_pages as halaman
import admin_lomba_store as store
import database

ID_EVENT = "lomba_keterangan_uji"
SEKARANG = 1_800_000_000
TOKEN = "token-uji"


def _tanpa_id(data):
    return {k: v for k, v in data.items() if k != "id"}


def _data(**tambahan):
    data = {
        "id": ID_EVENT, "nama": "Lomba Uji 2026", "nama_pendek": "Lomba Uji", "tanggal": "2026-12-20",
        "kelas_min": "1", "kelas_maks": "2", "target_harian": "2",
        "durasi_latihan_menit": "15", "durasi_simulasi_menit": "60", "jumlah_isian": "2", "isian_simulasi": "5",
    }
    return {**data, **tambahan}


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "uji.db"
    database.siapkan(path)
    monkeypatch.setattr(database, "BAWAAN", path)
    return path


def test_keterangan_tidak_dikirim_menjadi_none():
    assert store.periksa_isian(_data(), dengan_id=True)["keterangan"] is None


@pytest.mark.parametrize("mentah,hasil", [
    ("  Penyelenggara Corexis  ", "Penyelenggara Corexis"),
    ("", None),
    ("   ", None),
    ("x" * 80, "x" * 80),
])
def test_keterangan_dirapikan_kosong_jadi_none_dan_batas_80_diterima(mentah, hasil):
    assert store.periksa_isian(_data(keterangan=mentah), dengan_id=True)["keterangan"] == hasil


@pytest.mark.parametrize("mentah", ["x" * 81, "baris satu\nbaris dua", 12])
def test_keterangan_menolak_lebih_dari_80_karakter_multibaris_dan_bukan_teks(mentah):
    with pytest.raises(store.IsianTolak):
        store.periksa_isian(_data(keterangan=mentah), dengan_id=True)


def test_keterangan_disimpan_dibaca_dan_diubah_lewat_store(db):
    isian = store.periksa_isian(_data(keterangan="Penyelenggara Corexis"), dengan_id=True)
    store.buat_event(isian, "admin-uji", SEKARANG)
    assert store.ambil_event(ID_EVENT)["keterangan"] == "Penyelenggara Corexis"

    ubah = store.periksa_isian(_tanpa_id(_data(keterangan="Catatan baru")), dengan_id=False)
    assert store.ubah_event(ID_EVENT, ubah, "admin-uji", SEKARANG) is True
    assert [e["keterangan"] for e in store.daftar_event() if e["id"] == ID_EVENT] == ["Catatan baru"]


def test_baca_event_tanpa_kolom_keterangan_tidak_crash_dan_dibaca_null(db, monkeypatch):
    monkeypatch.setattr(store, "_punya_keterangan", lambda kon: False)
    store.buat_event(store.periksa_isian(_data(), dengan_id=True), "admin-uji", SEKARANG)

    assert store.ambil_event(ID_EVENT)["keterangan"] is None
    assert [e["keterangan"] for e in store.daftar_event() if e["id"] == ID_EVENT] == [None]


def test_form_keterangan_opsional_dengan_batas_80_dan_tanpa_required():
    html = halaman.halaman_baru(halaman.nilai_baru_kosong(), TOKEN)

    tag = re.search(r'<input type="text" name="keterangan"[^>]*>', html)
    assert tag is not None
    assert 'maxlength="80"' in tag.group(0) and "required" not in tag.group(0)


def test_nilai_form_ubah_membawa_keterangan_yang_tersimpan(db):
    store.buat_event(store.periksa_isian(_data(keterangan="Penyelenggara Corexis"), dengan_id=True),
                     "admin-uji", SEKARANG)

    nilai = halaman.nilai_dari_baris(store.ambil_event(ID_EVENT))

    assert nilai["keterangan"] == "Penyelenggara Corexis"
