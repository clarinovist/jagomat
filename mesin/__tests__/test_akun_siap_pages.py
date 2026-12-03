"""Renderer layar Akun siap (Pintu Masuk F4): escape, tanpa sandi/kontak/kode murid (data sintetis)."""
import akun_siap_pages as a


def _isi(**k):
    dasar = dict(nama_login="raka.p", nama_lengkap="Raka Pratama", kelas=4, cek_aktif=True)
    return a.halaman(**{**dasar, **k}).decode()


def test_menampilkan_nama_login_kelas_dan_satu_tombol_cek():
    isi = _isi()
    assert "raka.p" in isi and "Raka · Kelas 4" in isi and "Akun Raka sudah siap" in isi
    assert isi.count('action="/murid/cek/mulai"') == 1 and isi.count("<form") == 1


def test_tanpa_input_sandi_kontak_atau_kode_murid():
    isi = _isi()
    badan = isi.split("<body", 1)[1]
    for terlarang in ('type="password"', "JM-", "wa.me", "<input"):
        assert terlarang not in badan


def test_nilai_di_escape():
    isi = _isi(nama_login="<b>x</b>", nama_lengkap="<script>alert(1)</script> Z")
    assert "<script>alert" not in isi and "&lt;b&gt;x&lt;/b&gt;" in isi


def test_gerbang_cek_mati_hanya_ke_beranda():
    isi = _isi(cek_aktif=False, kelas=None, nama_lengkap="")
    assert "<form" not in isi and 'href="/murid"' in isi and "Akun Anak sudah siap" in isi
