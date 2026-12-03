"""Saran nama login (Pintu Masuk F2): murni dari isian, tanpa DB, selalu alias sah (data sintetis)."""
import saran_nama_login as s


def test_saran_dari_nama_lengkap_dan_kelas():
    assert s.saran("raka.p", "Raka Pratama", 4) == ("raka.pratama", "raka.p4")


def test_saran_tidak_mengulang_nama_yang_diminta():
    assert s.saran("raka.pratama", "Raka Pratama", None) == ()


def test_saran_membuang_calon_tidak_sah():
    # nama lengkap angka di depan -> alias wajib diawali huruf; kelas tanpa nama dasar dibuang
    assert s.saran("", "4 Budi", 3) == ()
    assert s.saran("ab", "Él Ñino", None) == ("el.nino",)


def test_saran_maksimal_dua_dan_panjang_terbatas():
    hasil = s.saran("a" * 40, "x" * 60, 5)
    assert len(hasil) <= s.MAKS_SARAN
    assert all(len(c) <= 40 for c in hasil)


def test_pesan_tanpa_saran_tidak_berubah():
    assert s.pesan_dengan_saran("Dipakai.", "raka.pratama", "Raka Pratama", None) == "Dipakai."
    assert s.pesan_dengan_saran("Dipakai.", "raka.p", "Raka Pratama", 4) == "Dipakai. Coba raka.pratama atau raka.p4."


def test_saran_tidak_membaca_db():
    import inspect
    sumber = inspect.getsource(s)
    for terlarang in ("sqlite3", "database", "admin_store", "open("):
        assert terlarang not in sumber
