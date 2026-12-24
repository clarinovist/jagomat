"""Akun orang tua: skema aditif, nomor login, sambungan wali-anak, dan PIN keluar mode anak (data sintetis)."""
import sqlite3
import threading

import pytest

import akun_ortu_store as ortu
import database
import kontak_akun

AKUN_A = "akun_" + "a" * 32
AKUN_B = "akun_" + "b" * 32
ADMIN = "akun_" + "c" * 32
WA_A = "081200000001"
WA_B = "081200000002"
KINI = 1800000000
WAKTU_KINI = "2027-01-15T08:00:00"
TABEL = {"ortu_login", "ortu_pin", "wali_anak"}


def _tambah_siswa(kon, nama: str) -> int:
    return kon.execute(
        "INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'koordinator-uji')", (nama,)
    ).lastrowid


@pytest.fixture
def jalur(tmp_path):
    berkas = tmp_path / "belajar.db"
    database.siapkan(berkas)
    with database.buka(berkas) as k:
        _tambah_siswa(k, "Anak Satu")
        _tambah_siswa(k, "Anak Dua")
        ortu.daftarkan_login(k, AKUN_A, WA_A, KINI)
        ortu.daftarkan_login(k, AKUN_B, WA_B, KINI)
    return berkas


@pytest.fixture
def kon(jalur):
    with database.buka(jalur) as k:
        yield k


@pytest.fixture
def anak(kon):
    return [b[0] for b in kon.execute("SELECT id FROM siswa ORDER BY id")]


def _objek(kon, jenis: str) -> set:
    return {b[0] for b in kon.execute("SELECT name FROM sqlite_master WHERE type = ?", (jenis,))}


def _sambung(kon, id_akun, siswa_id, kini=KINI):
    return ortu.sambungkan(kon, id_akun, siswa_id, ADMIN, "pemohon sudah dipastikan", kini)


def _cabut(kon, id_akun, siswa_id):
    return ortu.cabut(kon, id_akun, siswa_id, ADMIN, "salah sambung", KINI + 60)


def _gagal(kon, id_akun=AKUN_A) -> int:
    return kon.execute("SELECT gagal_beruntun FROM ortu_pin WHERE id_akun = ?", (id_akun,)).fetchone()[0]


# --- skema -------------------------------------------------------------------------------------------


def test_skema_dibuat_aditif_dan_idempoten(tmp_path):
    berkas = tmp_path / "b.db"
    database.siapkan(berkas)
    database.siapkan(berkas)
    with database.buka(berkas) as k:
        assert TABEL <= _objek(k, "table")
        assert {"idx_wali_anak_aktif", "idx_wali_anak_akun"} <= _objek(k, "index")
        assert {"wali_anak_tolak_ubah_inti", "wali_anak_tolak_ubah_dicabut",
                "wali_anak_tolak_delete"} <= _objek(k, "trigger")


def test_skema_dipasang_di_atas_basis_berisi_data(jalur):
    with database.buka(jalur) as k:
        for tabel in ("wali_anak", "ortu_pin", "ortu_login"):
            k.execute("DROP TABLE " + tabel)
        sebelum = [tuple(b) for b in k.execute("SELECT id, nama, pemilik FROM siswa ORDER BY id")]
    database.siapkan(jalur)
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        assert TABEL <= _objek(k, "table")
        assert [tuple(b) for b in k.execute("SELECT id, nama, pemilik FROM siswa ORDER BY id")] == sebelum
        assert k.execute("PRAGMA foreign_key_check").fetchone() is None


def test_fk_aktif_pada_sambungan_dan_pin(kon, anak):
    assert kon.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("INSERT INTO wali_anak(id_akun, siswa_id, dibuat, oleh, alasan) "
                    "VALUES (?, ?, 'w', 'x', 'y')", (ADMIN, anak[0]))
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("INSERT INTO ortu_pin(id_akun, garam, kunci, iterasi, dibuat, diperbarui) "
                    "VALUES (?, 'aa', 'bb', 1, 'w', 'w')", (ADMIN,))


@pytest.mark.parametrize("wa", ["0812", "621234567890", "62812345678a0", "+6281200000009"])
def test_check_nomor_di_basis_menolak_bentuk_salah(kon, wa):
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("INSERT INTO ortu_login(id_akun, wa, dibuat, diperbarui) VALUES (?, ?, 'w', 'w')",
                    (ADMIN, wa))


@pytest.mark.parametrize("hitungan", [-1, 6])
def test_check_hitungan_gagal_di_basis(kon, hitungan):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("UPDATE ortu_pin SET gagal_beruntun = ? WHERE id_akun = ?", (hitungan, AKUN_A))


def test_check_tiga_kolom_pencabutan_harus_serentak(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("UPDATE wali_anak SET dicabut = 'w'")


# --- nomor login -------------------------------------------------------------------------------------


def test_nomor_disimpan_ternormalisasi_dan_dicari_dari_bentuk_apa_pun(kon):
    assert kon.execute("SELECT wa FROM ortu_login WHERE id_akun = ?", (AKUN_A,)).fetchone()[0] == "6281200000001"
    for bentuk in ("081200000001", "+62 812-0000-0001", "6281200000001"):
        assert ortu.id_akun_dari_wa(kon, bentuk) == AKUN_A


@pytest.mark.parametrize("masukan", ["089999999999", "bukan nomor", "", None, "guru"])
def test_nomor_tak_dikenal_atau_tak_sah_tidak_menunjuk_akun(kon, masukan):
    assert ortu.id_akun_dari_wa(kon, masukan) is None


def test_nomor_ganda_ditolak_dengan_galat_domain_tanpa_nomor(kon):
    with pytest.raises(ortu.NomorSudahTerdaftar) as galat:
        ortu.daftarkan_login(kon, ADMIN, "+62 812 0000 0001", KINI)
    assert "81200000001" not in str(galat.value)
    assert ortu.id_akun_dari_wa(kon, WA_A) == AKUN_A


def test_daftar_ulang_pasangan_sama_tidak_menggandakan(kon):
    ortu.daftarkan_login(kon, AKUN_A, "+6281200000001", KINI + 500)
    baris = [tuple(b) for b in kon.execute("SELECT wa, dibuat, diperbarui FROM ortu_login WHERE id_akun = ?",
                                           (AKUN_A,))]
    assert baris == [("6281200000001", WAKTU_KINI, WAKTU_KINI)]


def test_akun_terdaftar_tidak_bisa_didaftarkan_dengan_nomor_lain(kon):
    with pytest.raises(ortu.AkunSudahTerdaftar):
        ortu.daftarkan_login(kon, AKUN_A, "081200000009", KINI)
    assert ortu.id_akun_dari_wa(kon, WA_A) == AKUN_A


@pytest.mark.parametrize("masukan", ["12345", "", None, "0812-abc"])
def test_daftar_nomor_tak_sah_ditolak(kon, masukan):
    with pytest.raises(ValueError) as galat:
        ortu.daftarkan_login(kon, ADMIN, masukan, KINI)
    assert str(galat.value) == ortu.PESAN_NOMOR_TIDAK_SAH


@pytest.mark.parametrize("id_akun", ["", "akun_xyz", "ortu-lama", None, 5])
def test_id_akun_tak_sah_ditolak(kon, anak, id_akun):
    with pytest.raises(ValueError):
        ortu.daftarkan_login(kon, id_akun, "081200000009", KINI)
    with pytest.raises(ValueError):
        _sambung(kon, id_akun, anak[0])
    with pytest.raises(ValueError):
        ortu.anak_dari(kon, id_akun)
    with pytest.raises(ValueError):
        ortu.pasang_pin(kon, id_akun, "4821", KINI)
    with pytest.raises(ValueError):
        ortu.periksa_pin(kon, id_akun, "4821", KINI)


def test_ganti_wa_memindahkan_nomor_dan_menjaga_dibuat(kon):
    ortu.ganti_wa(kon, AKUN_A, "081200000009", KINI + 60)
    assert ortu.id_akun_dari_wa(kon, WA_A) is None
    assert ortu.id_akun_dari_wa(kon, "081200000009") == AKUN_A
    dibuat, diperbarui = kon.execute("SELECT dibuat, diperbarui FROM ortu_login WHERE id_akun = ?",
                                     (AKUN_A,)).fetchone()
    assert (dibuat, diperbarui) == (WAKTU_KINI, "2027-01-15T08:01:00")


def test_ganti_wa_ke_nomor_milik_akun_lain_ditolak(kon):
    with pytest.raises(ortu.NomorSudahTerdaftar):
        ortu.ganti_wa(kon, AKUN_A, WA_B, KINI)
    assert ortu.id_akun_dari_wa(kon, WA_A) == AKUN_A


def test_ganti_wa_akun_tak_terdaftar_ditolak(kon):
    with pytest.raises(ortu.AkunTidakTerdaftar):
        ortu.ganti_wa(kon, ADMIN, "081200000009", KINI)


def test_fungsi_tidak_commit_sendiri(jalur):
    with pytest.raises(RuntimeError):
        with database.buka(jalur) as k:
            ortu.daftarkan_login(k, ADMIN, "081200000009", KINI)
            raise RuntimeError("batalkan")
    with database.buka(jalur) as k:
        assert ortu.id_akun_dari_wa(k, "081200000009") is None


# --- sambungan wali-anak -----------------------------------------------------------------------------


def test_sambungkan_mencatat_jejak_dan_bisa_dibaca(kon, anak):
    assert _sambung(kon, AKUN_A, anak[0]) is True
    assert ortu.anak_dari(kon, AKUN_A) == [anak[0]]
    assert ortu.tersambung(kon, AKUN_A, anak[0]) is True
    assert ortu.wali_dari(kon, anak[0]) == AKUN_A
    baris = tuple(kon.execute("SELECT dibuat, oleh, alasan, dicabut FROM wali_anak").fetchone())
    assert baris == (WAKTU_KINI, ADMIN, "pemohon sudah dipastikan", None)


def test_satu_akun_memegang_beberapa_anak(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    _sambung(kon, AKUN_A, anak[1])
    assert ortu.anak_dari(kon, AKUN_A) == anak


def test_antar_akun_terisolasi(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    _sambung(kon, AKUN_B, anak[1])
    assert ortu.anak_dari(kon, AKUN_A) == [anak[0]]
    assert ortu.anak_dari(kon, AKUN_B) == [anak[1]]
    assert ortu.tersambung(kon, AKUN_B, anak[0]) is False
    assert _cabut(kon, AKUN_B, anak[0]) is False
    assert ortu.wali_dari(kon, anak[0]) == AKUN_A


def test_sambungkan_ulang_pasangan_sama_idempoten(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    assert _sambung(kon, AKUN_A, anak[0], KINI + 500) is False
    assert [tuple(b) for b in kon.execute("SELECT dibuat FROM wali_anak")] == [(WAKTU_KINI,)]


def test_wali_kedua_ditolak(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    with pytest.raises(ortu.AnakSudahPunyaWali) as galat:
        _sambung(kon, AKUN_B, anak[0])
    assert AKUN_A not in str(galat.value)
    assert ortu.wali_dari(kon, anak[0]) == AKUN_A
    assert ortu.anak_dari(kon, AKUN_B) == []


def test_sambungkan_akun_atau_anak_tak_ada_ditolak(kon, anak):
    with pytest.raises(ortu.AkunTidakTerdaftar):
        _sambung(kon, ADMIN, anak[0])
    with pytest.raises(ortu.AnakTidakAda):
        _sambung(kon, AKUN_A, 9999)
    assert kon.execute("SELECT COUNT(*) FROM wali_anak").fetchone()[0] == 0


@pytest.mark.parametrize("siswa_id", [0, -1, True, "1", None, 1.0])
def test_siswa_id_tak_sah_ditolak(kon, siswa_id):
    for panggil in (lambda: _sambung(kon, AKUN_A, siswa_id), lambda: _cabut(kon, AKUN_A, siswa_id),
                    lambda: ortu.tersambung(kon, AKUN_A, siswa_id), lambda: ortu.wali_dari(kon, siswa_id)):
        with pytest.raises(ValueError):
            panggil()


@pytest.mark.parametrize("oleh,alasan", [
    ("", "x"), ("o" * 65, "x"), (None, "x"), (ADMIN, ""), (ADMIN, "   "), (ADMIN, "a" * 201), (ADMIN, None),
])
def test_pelaku_dan_alasan_wajib_dalam_batas(kon, anak, oleh, alasan):
    with pytest.raises(ValueError):
        ortu.sambungkan(kon, AKUN_A, anak[0], oleh, alasan, KINI)
    _sambung(kon, AKUN_A, anak[0])
    with pytest.raises(ValueError):
        ortu.cabut(kon, AKUN_A, anak[0], oleh, alasan, KINI)
    assert ortu.tersambung(kon, AKUN_A, anak[0]) is True


def test_nomor_sama_di_kontak_anak_tidak_menyambungkan_apa_pun(kon, anak):
    kontak_akun.simpan(kon, ADMIN, "6281200000009", WAKTU_KINI)
    ortu.daftarkan_login(kon, "akun_" + "d" * 32, "081200000009", KINI)
    assert kon.execute("SELECT COUNT(*) FROM wali_anak").fetchone()[0] == 0


def test_sesudah_dicabut_tidak_tersambung_lagi(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    assert _cabut(kon, AKUN_A, anak[0]) is True
    assert ortu.tersambung(kon, AKUN_A, anak[0]) is False
    assert ortu.wali_dari(kon, anak[0]) is None
    assert ortu.anak_dari(kon, AKUN_A) == []
    assert _cabut(kon, AKUN_A, anak[0]) is False
    baris = tuple(kon.execute("SELECT dicabut, dicabut_oleh, dicabut_alasan FROM wali_anak").fetchone())
    assert baris == ("2027-01-15T08:01:00", ADMIN, "salah sambung")


def test_cabut_lalu_sambungkan_ke_akun_lain(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    _cabut(kon, AKUN_A, anak[0])
    assert _sambung(kon, AKUN_B, anak[0]) is True
    assert ortu.wali_dari(kon, anak[0]) == AKUN_B
    assert ortu.tersambung(kon, AKUN_A, anak[0]) is False
    assert kon.execute("SELECT COUNT(*) FROM wali_anak").fetchone()[0] == 2


@pytest.mark.parametrize("kolom,nilai", [
    ("id", 99), ("id_akun", AKUN_B), ("siswa_id", 2), ("dibuat", "lain"), ("oleh", "lain"), ("alasan", "lain"),
])
def test_trigger_menolak_ubah_kolom_identitas(kon, anak, kolom, nilai):
    _sambung(kon, AKUN_A, anak[0])
    with pytest.raises(sqlite3.IntegrityError, match="wali_anak"):
        kon.execute("UPDATE wali_anak SET %s = ?" % kolom, (nilai,))


def test_trigger_menolak_ubah_baris_yang_sudah_dicabut(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    _cabut(kon, AKUN_A, anak[0])
    with pytest.raises(sqlite3.IntegrityError, match="wali_anak"):
        kon.execute("UPDATE wali_anak SET dicabut = NULL, dicabut_oleh = NULL, dicabut_alasan = NULL")
    with pytest.raises(sqlite3.IntegrityError, match="wali_anak"):
        kon.execute("UPDATE wali_anak SET dicabut_alasan = 'lain'")


def test_trigger_menolak_hapus_langsung_selama_anak_ada(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    with pytest.raises(sqlite3.IntegrityError, match="wali_anak"):
        kon.execute("DELETE FROM wali_anak")


def test_hapus_siswa_ikut_membersihkan_sambungan(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    _cabut(kon, AKUN_A, anak[0])
    _sambung(kon, AKUN_B, anak[0])
    _sambung(kon, AKUN_A, anak[1])
    kon.execute("DELETE FROM siswa WHERE id = ?", (anak[0],))
    assert [tuple(b) for b in kon.execute("SELECT siswa_id FROM wali_anak")] == [(anak[1],)]
    assert kon.execute("PRAGMA foreign_key_check").fetchone() is None


def test_login_yang_masih_tersambung_tidak_bisa_dihapus(kon, anak):
    _sambung(kon, AKUN_A, anak[0])
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("DELETE FROM ortu_login WHERE id_akun = ?", (AKUN_A,))
    assert ortu.id_akun_dari_wa(kon, "6281200000001") == AKUN_A


def test_login_bisa_dihapus_sesudah_dicabut_dan_jejak_tanpa_nomor(kon, anak):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    _sambung(kon, AKUN_A, anak[0])
    _cabut(kon, AKUN_A, anak[0])
    kon.execute("DELETE FROM ortu_login WHERE id_akun = ?", (AKUN_A,))
    assert ortu.id_akun_dari_wa(kon, "6281200000001") is None
    assert not ortu.ada_pin(kon, AKUN_A)
    jejak = [tuple(b) for b in kon.execute("SELECT * FROM wali_anak WHERE id_akun = ?", (AKUN_A,))]
    assert len(jejak) == 1 and "6281200000001" not in str(jejak)


def test_id_akun_login_tidak_bisa_diubah(kon):
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("UPDATE ortu_login SET id_akun = 'lain' WHERE id_akun = ?", (AKUN_A,))


def test_hapus_login_tanpa_sambungan_membawa_pin(kon):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    kon.execute("DELETE FROM ortu_login WHERE id_akun = ?", (AKUN_A,))
    assert ortu.ada_pin(kon, AKUN_A) is False


# --- PIN ---------------------------------------------------------------------------------------------


def test_pin_tersimpan_sebagai_hash(kon):
    assert ortu.ada_pin(kon, AKUN_A) is False
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    assert ortu.ada_pin(kon, AKUN_A) is True
    baris = tuple(kon.execute("SELECT garam, kunci, iterasi, gagal_beruntun FROM ortu_pin").fetchone())
    assert "4821" not in "".join(str(x) for x in baris[:2])
    assert baris[3] == 0


def test_periksa_tanpa_pin_tersimpan_salah(kon):
    assert ortu.periksa_pin(kon, AKUN_A, "4821", KINI) == ortu.PIN_SALAH


@pytest.mark.parametrize("nilai", ["", "123", "99999", "12a4", None, 1234])
def test_pasang_pin_tak_sah_ditolak_tanpa_menyebut_pin(kon, nilai):
    with pytest.raises(ValueError) as galat:
        ortu.pasang_pin(kon, AKUN_A, nilai, KINI)
    assert str(galat.value) == "PIN harus 4 angka."
    assert ortu.ada_pin(kon, AKUN_A) is False


def test_pasang_pin_akun_tak_terdaftar_ditolak(kon):
    with pytest.raises(ortu.AkunTidakTerdaftar):
        ortu.pasang_pin(kon, ADMIN, "4821", KINI)


def test_pin_cocok_salah_dan_hitungan_kembali_nol(kon):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    assert ortu.periksa_pin(kon, AKUN_A, "4821", KINI) == ortu.PIN_COCOK
    for ke in range(1, 5):
        assert ortu.periksa_pin(kon, AKUN_A, "0000", KINI) == ortu.PIN_SALAH
        assert _gagal(kon) == ke
    assert ortu.periksa_pin(kon, AKUN_A, "4821", KINI) == ortu.PIN_COCOK
    assert _gagal(kon) == 0


@pytest.mark.parametrize("masukan", ["", "123", "12345", "abcd", None, 4821])
def test_masukan_bukan_empat_angka_dihitung_salah(kon, masukan):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    assert ortu.periksa_pin(kon, AKUN_A, masukan, KINI) == ortu.PIN_SALAH
    assert _gagal(kon) == 1


def test_lima_kali_salah_terkunci_dan_pin_benar_pun_ditolak(kon):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    hasil = [ortu.periksa_pin(kon, AKUN_A, "0000", KINI) for _ in range(5)]
    assert hasil == [ortu.PIN_SALAH] * 4 + [ortu.PIN_TERKUNCI]
    assert ortu.periksa_pin(kon, AKUN_A, "4821", KINI) == ortu.PIN_TERKUNCI
    assert ortu.periksa_pin(kon, AKUN_A, "0000", KINI) == ortu.PIN_TERKUNCI
    assert _gagal(kon) == 5


def test_terkunci_bertahan_sesudah_koneksi_baru(jalur):
    with database.buka(jalur) as k:
        ortu.pasang_pin(k, AKUN_A, "4821", KINI)
        for _ in range(5):
            ortu.periksa_pin(k, AKUN_A, "0000", KINI)
    with database.buka(jalur) as k:
        assert ortu.periksa_pin(k, AKUN_A, "4821", KINI) == ortu.PIN_TERKUNCI


def test_buka_kunci_mengembalikan_hitungan(kon):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    for _ in range(5):
        ortu.periksa_pin(kon, AKUN_A, "0000", KINI)
    assert ortu.buka_kunci_pin(kon, AKUN_A, KINI) is True
    assert _gagal(kon) == 0
    assert ortu.periksa_pin(kon, AKUN_A, "4821", KINI) == ortu.PIN_COCOK
    assert ortu.buka_kunci_pin(kon, AKUN_B, KINI) is False


def test_pasang_pin_baru_mengembalikan_hitungan(kon):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    for _ in range(5):
        ortu.periksa_pin(kon, AKUN_A, "0000", KINI)
    ortu.pasang_pin(kon, AKUN_A, "1357", KINI + 60)
    assert _gagal(kon) == 0
    assert ortu.periksa_pin(kon, AKUN_A, "4821", KINI) == ortu.PIN_SALAH
    assert ortu.periksa_pin(kon, AKUN_A, "1357", KINI) == ortu.PIN_COCOK


def test_kunci_pin_satu_akun_tidak_mengenai_akun_lain(kon):
    ortu.pasang_pin(kon, AKUN_A, "4821", KINI)
    ortu.pasang_pin(kon, AKUN_B, "1357", KINI)
    for _ in range(5):
        ortu.periksa_pin(kon, AKUN_A, "0000", KINI)
    assert _gagal(kon, AKUN_B) == 0
    assert ortu.periksa_pin(kon, AKUN_B, "4821", KINI) == ortu.PIN_SALAH
    assert ortu.periksa_pin(kon, AKUN_B, "1357", KINI) == ortu.PIN_COCOK


def _tebak_di_utas(jalur, hasil: list) -> threading.Thread:
    def jalankan():
        with database.buka(jalur) as k:
            hasil.append(ortu.periksa_pin(k, AKUN_A, "0000", KINI))

    utas = threading.Thread(target=jalankan)
    utas.start()
    return utas


def test_dua_koneksi_menaikkan_hitungan_tanpa_saling_timpa(jalur):
    with database.buka(jalur) as k:
        ortu.pasang_pin(k, AKUN_A, "4821", KINI)
    hasil = []
    with database.buka(jalur) as k:
        ortu.periksa_pin(k, AKUN_A, "0000", KINI)  # belum di-commit
        utas = _tebak_di_utas(jalur, hasil)
        utas.join(0.3)
        assert utas.is_alive(), "koneksi kedua harus menunggu koneksi pertama"
    utas.join(10)
    assert hasil == [ortu.PIN_SALAH]
    with database.buka(jalur) as k:
        assert _gagal(k) == 2


def test_tebakan_serentak_tidak_melewati_batas(jalur):
    with database.buka(jalur) as k:
        ortu.pasang_pin(k, AKUN_A, "4821", KINI)
    hasil = []
    for utas in [_tebak_di_utas(jalur, hasil) for _ in range(8)]:
        utas.join(20)
    assert sorted(hasil) == [ortu.PIN_SALAH] * 4 + [ortu.PIN_TERKUNCI] * 4
    with database.buka(jalur) as k:
        assert _gagal(k) == 5
