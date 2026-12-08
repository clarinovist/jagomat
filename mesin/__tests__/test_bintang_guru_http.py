"""Bintang guru di halaman admin Guru (KP-32) lewat HTTP nyata + bobot Aturan les. Data SINTETIS; pembaca metrik diganti
(sudah diuji sendiri di test_bintang_guru_baca) supaya peringkat, ambang minimal, dan privasi diuji di permukaan HTML."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

import admin_http
import admin_security
import auth
import bintang_guru as B
import bintang_guru_baca as R
import database
import guru_status
import lembaga_store
import pengaturan_les as pl
from test_admin_guru_rumah import LEMBAGA_GURU, MANDIRI, RUTE, _id, siap  # noqa: F401
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: F401
from test_pengaturan_les import _isian

RUTE_ATURAN = "/admin/kelas/pengaturan-les"
ORIGIN = {"Sec-Fetch-Site": "same-origin"}
SANDI = "sandi-bintang-123"
PENUH = B.Metrik(izin=0, ubah=0, pengganti=(2, 2), lanjut=(5, 5))
BAGUS = B.Metrik(izin=1, ubah=0, pengganti=(2, 2), lanjut=(4, 5))
SEDANG = B.Metrik(izin=2, ubah=1, pengganti=(1, 2), lanjut=(1, 2))
KURANG = B.Metrik(izin=0, ubah=0)                 # hanya satu hal: bintang tidak tampil
METRIK = {
    "bintang-a": PENUH, "bintang-b": BAGUS, "bintang-c": SEDANG, "bintang-d": PENUH, "bintang-e": KURANG,
    "bintang-f": PENUH,
}
KOSONG = B.Metrik(izin=None, ubah=None, pengganti=None, lanjut=None)


@pytest.fixture()
def guru_bintang(siap, monkeypatch):  # noqa: F811
    """Enam guru anggota lembaga; metrik palsu per nama (id akun diterjemahkan)."""
    with siap.buka() as kon:
        lid = int(lembaga_store.lembaga_milik(kon, LEMBAGA_GURU)["id"])
        for nama in METRIK:
            auth.tambah_akun(nama, SANDI, "guru")
            lembaga_store.tambah_anggota(kon, lembaga_id=lid, guru=nama)
    peta = {_id(nama): metrik for nama, metrik in METRIK.items()}
    siap.peta_metrik = peta

    def palsu(guru_ids, kini, *, path_admin):
        return R.HasilBaca({i: peta.get(i, KOSONG) for i in guru_ids}, R.bulan_dari(kini), ())

    monkeypatch.setattr(R, "baca", palsu)
    return siap


def _halaman(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    kode, isi, _ = _minta(server, RUTE, cookie=token)
    assert kode == 200
    return isi


def _kartu(isi):
    return isi.split('id="guru-terbaik"', 1)[1].split("</section>", 1)[0]


def _urutan_kartu(isi):
    return re.findall(r'<a href="[^"]+">([^<]+)</a></b>', _kartu(isi))


def _sel(isi, nama):
    tabel = isi.split("Daftar guru", 1)[1]
    baris = [b for b in tabel.split("<tr>") if (">%s</a>" % nama) in b]
    assert len(baris) == 1, nama
    return re.search(r'<td data-l="Bintang">(.*?)</td>', baris[0], re.S).group(1)


# --- tampilan ---------------------------------------------------------------------------------------------

def test_tanpa_data_kartu_menjelaskan_dan_kolom_bintang_belum_cukup_data(siap):
    isi = _halaman(siap)
    kartu = _kartu(isi)
    assert "Guru terbaik · " in kartu and "(berjalan)" in kartu
    assert "Belum ada guru dengan data cukup bulan ini" in kartu
    assert "Cara menghitung bintang" in kartu and "bukan dari penilaian admin" in kartu
    assert '<th scope="col">Bintang</th>' in isi
    assert _sel(isi, MANDIRI) == '<span class="admin-sel-sub">belum ada</span>'


def test_cara_menghitung_jujur_menyebut_hal_yang_belum_dihitung(siap):
    kartu = _kartu(_halaman(siap))
    belum = kartu.split("Belum dihitung karena datanya belum ada atau fiturnya belum dinyalakan: ", 1)[1].split(".", 1)[0]
    for label in ("hadir sesuai jadwal", "tanpa keluhan", "laporan sesi tepat waktu"):
        assert label in belum
    assert "hadir sesuai jadwal (25%)" in kartu and "murid lanjut paket (20%)" in kartu


def test_top_tiga_hanya_yang_bintangnya_tampil_dan_terurut(guru_bintang):
    isi = _halaman(guru_bintang)
    assert _urutan_kartu(isi) == ["bintang-a", "bintang-d", "bintang-f"]       # tiga PENUH, nama menaik
    kartu = _kartu(isi)
    assert "Peringkat 1" in kartu and "Peringkat 3" in kartu and "Peringkat 4" not in kartu
    assert "★ 5,0" in kartu and "dihitung dari 3 dari 6 hal" in kartu
    assert "Tidak pernah izin atau ganti jadwal" in kartu and "Selalu siap jadi pengganti" in kartu
    assert "Tanpa keluhan" not in kartu                                         # keluhan tak punya data


def test_guru_data_kurang_tidak_masuk_kartu_dan_tabel_menulis_belum_cukup(guru_bintang):
    isi = _halaman(guru_bintang)
    assert "bintang-e" not in _kartu(isi)
    assert _sel(isi, "bintang-e") == '<span class="admin-sel-sub">belum ada</span>'
    assert _sel(isi, "bintang-a") == '<b class="admin-bintang-angka">★ 5.0</b>'
    assert _sel(isi, "bintang-c") == '<b class="admin-bintang-angka">★ 2.7</b>'


def test_guru_nonaktif_tidak_dinilai_dan_tidak_jadi_terbaik(guru_bintang):
    akun = auth.cari_akun("bintang-a")
    guru_status.nonaktifkan(akun["id_akun"], auth.revisi_auth(akun), _id("Admin-C"), 1_800_000_000)
    isi = _halaman(guru_bintang)
    assert _urutan_kartu(isi) == ["bintang-d", "bintang-f", "bintang-b"]
    token = _login(guru_bintang, "Admin-C", SANDI_ADMIN)
    kode, nonaktif, _ = _minta(guru_bintang, RUTE + "&status=nonaktif", cookie=token)
    assert kode == 200 and _sel(nonaktif, "bintang-a") == '<span class="admin-redup">—</span>'


def test_kartu_terbaik_berjajar_tiga_dan_peringkat_satu_disorot(guru_bintang):
    isi = _halaman(guru_bintang)
    assert 'class="admin-antrean admin-guru-terbaik"' in _kartu(isi)
    assert ".admin-guru-terbaik > li:first-child" in isi
    assert "grid-template-columns: repeat(3,minmax(0,1fr))" in isi


def test_tombol_penghargaan_hanya_di_guru_peringkat_satu(guru_bintang):
    kartu = _kartu(_halaman(guru_bintang))
    butir = kartu.split('<li class="admin-antrean-item">')[1:]
    assert len(butir) == 3 and "Peringkat 1" in butir[0]
    assert "Beri penghargaan" in butir[0] and 'name="reauth"' in butir[0]
    assert all("Beri penghargaan" not in b and "<form" not in b for b in butir[1:])
    assert "hadiah" not in kartu.lower()


def test_bobot_aturan_les_dipakai_untuk_peringkat_dan_penjelasan(guru_bintang):
    # b: izin 1, lanjut 80%; c: izin 2+ubah 1, lanjut 50%. Lanjut berbobot besar memperlebar selisih tetapi urutan b > c tetap.
    with guru_bintang.buka() as kon:
        pl.simpan(kon, _isian(bobot_bintang_hadir="0", bobot_bintang_izin="0", bobot_bintang_keluhan="0",
                              bobot_bintang_pengganti="0", bobot_bintang_lapor="0", bobot_bintang_lanjut="100"),
                  "akun_admin", "2026-12-02T00:00:00")
    isi = _halaman(guru_bintang)
    kartu = _kartu(isi)
    assert "murid lanjut paket (100%)" in kartu and "hadir sesuai jadwal (0%)" in kartu
    assert _sel(isi, "bintang-b") == '<b class="admin-bintang-angka">★ 4.0</b>'           # 80% lanjut -> 4,0
    assert _sel(isi, "bintang-c") == '<b class="admin-bintang-angka">★ 2.5</b>'           # 50% lanjut -> 2,5


def test_nama_guru_di_kartu_di_escape(guru_bintang, monkeypatch):
    kasar = "<b>x</b>"
    import admin_guru_bintang as GB
    asli = GB.ringkas

    def ringkas(kon, guru, kini, *, path_admin):
        hasil = asli(kon, guru, kini, path_admin=path_admin)
        nama = {i: kasar for i in hasil.nama}
        return GB.RingkasBintang(hasil.hasil, hasil.terbaik, nama, hasil.bulan, hasil.belum, hasil.gagal, hasil.bobot)

    monkeypatch.setattr(GB, "ringkas", ringkas)
    kartu = _kartu(_halaman(guru_bintang))
    assert "<b>x</b>" not in kartu and "&lt;b&gt;x&lt;/b&gt;" in kartu


def test_bukan_admin_mendapat_404_identik_tanpa_bintang(guru_bintang):
    token = _login(guru_bintang, "bintang-a", SANDI)
    acuan = _minta(guru_bintang, "/admin/tidak-ada-sama-sekali", cookie=token)
    kode, isi, _ = _minta(guru_bintang, RUTE, cookie=token)
    assert (kode, isi) == (acuan[0], acuan[1]) and kode == 404
    assert "Guru terbaik" not in isi and "★" not in isi


def test_bintang_tidak_ada_di_sisi_guru_dan_orang_tua(guru_bintang):
    token = _login(guru_bintang, "bintang-a", SANDI)
    for jalur in ("/guru", "/guru/murid", "/akun", "/"):
        kode, isi, _ = _minta(guru_bintang, jalur, cookie=token)
        assert "Guru terbaik" not in isi and "Cara menghitung bintang" not in isi and "bintang guru" not in isi.lower(), jalur


def test_hanya_modul_admin_yang_memakai_bintang_guru():
    """Penjaga permukaan: bintang guru tidak boleh bocor ke modul murid, orang tua, atau Panel Guru."""
    akar = Path(__file__).resolve().parent.parent
    pemakai = {p.name for p in akar.glob("*.py")
               if re.search(r"\bbintang_guru(_baca)?\b|\badmin_guru_bintang", p.read_text(encoding="utf-8"))}
    assert pemakai == {
        "bintang_guru_baca.py", "admin_guru_bintang.py", "admin_guru_bintang_pages.py",
        "admin_guru_baca.py", "admin_guru_penghargaan_http.py", "admin_guru_rumah_pages.py", "pengaturan_les.py",
    }


# --- bobot di Aturan les ----------------------------------------------------------------------------------------

def _form_aturan(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    kode, isi, _ = _minta(server, RUTE_ATURAN, cookie=token)
    assert kode == 200
    return token, isi


def _jumlah():
    with database.buka() as kon:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE name='pengaturan_les'").fetchone()
        return kon.execute("SELECT COUNT(*) FROM pengaturan_les").fetchone()[0] if ada else 0


def test_aturan_les_menampilkan_enam_bobot_dengan_petunjuk_jumlah_100(siap):
    _token, isi = _form_aturan(siap)
    for kunci in pl.KUNCI_BOBOT_BINTANG.values():
        assert 'name="%s"' % kunci in isi
    assert "jumlah keenam bobot harus tepat 100" in isi and "Bintang guru" in isi
    assert 'name="bintang_tiga_persen"' in isi          # bintang tugas anak tidak tertukar


def _kirim(server, token, **ubah):
    akun = auth.cari_akun("Admin-C")
    tanda = {"csrf": admin_http._csrf(akun, token),
             "tinjauan": admin_security.buat_tinjauan(akun, token, "pengaturan_les_simpan",
                                                      {"target_id": "pengaturan", "target_revisi": pl.revisi()}),
             "reauth": SANDI_ADMIN}
    return _minta(server, RUTE_ATURAN, data={**tanda, **_isian(**ubah)}, cookie=token, headers=ORIGIN)


def test_simpan_bobot_berjumlah_100_berlaku_dan_penjelasan_ikut(siap):
    token, _ = _form_aturan(siap)
    kode, _isi, _ = _kirim(siap, token, bobot_bintang_hadir="10", bobot_bintang_lanjut="35")
    assert kode == 303 and _jumlah() == 2
    assert pl.bobot_bintang(pl.semua())[B.LANJUT] == 35 and pl.bobot_bintang(pl.semua())[B.HADIR] == 10
    assert "murid lanjut paket (35%)" in _kartu(_halaman(siap))


@pytest.mark.parametrize("ubah", [
    {"bobot_bintang_hadir": "26"},                                  # jumlah 101
    {"bobot_bintang_hadir": "24"},                                  # jumlah 99
    {"bobot_bintang_hadir": "101", "bobot_bintang_izin": "-1"},
    {"bobot_bintang_lapor": "1e1"},
    {"bobot_bintang_lanjut": ""},
])
def test_bobot_tidak_berjumlah_100_atau_di_luar_batas_ditolak_tanpa_tulis(siap, ubah):
    token, _ = _form_aturan(siap)
    kode, isi, _ = _kirim(siap, token, **ubah)
    assert kode == 400 and "jumlah bobot bintang guru" in isi
    assert _jumlah() == 0 and pl.bobot_bintang(pl.semua()) == B.BOBOT_BAWAAN
