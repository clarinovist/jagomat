"""Tabel Murid Panel Guru v2 satu tabel (T4a-6, mockup diagnosis) dan status profil murid (T4d-3).

Data sintetis dari fixture `dunia` (test_guru_anak_v2): guru A memegang Private Beta dan Titipan (pemilik B) serta anak
akun Rumah dan Alfa (Mini, bukan Private). Guru B memegang Private Delta dan anak akun Titipan. Tanpa kontak orang tua.
"""
from __future__ import annotations

import re
from contextlib import closing

import pytest

import admin_store
import auth
import database
import guru_izin
import guru_diagnosis_baca as diag
import guru_murid_baca as baca
import guru_murid_pages
import guru_v2_pages
import guru_v2_shell as S
import jadwal_store as js
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_anak_v2 import LOGIN_A, berkas_ekstra, dunia, v2_hidup  # noqa: F401

TOPIK = "pola-bilangan"
RUTE = "/guru/murid"
JENIS_CHIP = (("", "Semua"), ("private", "Private"), ("mini", "Mini Class"), ("anak", "Anak saya"),
              ("tinjau", "Perlu ditinjau"))
JAM_LEWAT_14_HARI = "2026-12-10T02:00:00"  # 20 hari sesudah akses pertama fixture (20 Nov): tidak lagi Baru


def _order(order_id: str) -> str:
    return "/guru/murid/%s" % order_id


def _anak(sid: int) -> str:
    return "/guru/anak/%d" % sid


def _isi(server, akun, query: str = "") -> str:
    kode, isi, _ = server.minta(RUTE + ("?" + query if query else ""), auth=akun)
    assert kode == 200, isi[:200]
    return isi


def _baris(isi: str) -> list:
    """Baris data tabel Murid (tanpa baris pesan kosong)."""
    tbody = isi.split("<tbody>", 1)[1].split("</tbody>", 1)[0]
    return re.findall(r"<tr data-kelas=.*?</tr>", tbody)


def _tautan(isi: str) -> list:
    """Tautan profil tiap baris, berurutan seperti di layar."""
    return [re.search(r'class="[^"]*lnk-nama" href="([^"]+)"', b).group(1) for b in _baris(isi)]


def _per_tautan(isi: str) -> dict:
    return dict(zip(_tautan(isi), _baris(isi)))


def _sel(baris: str) -> list:
    """Sel satu baris: Murid, Jenis, Kelas, Sesi berikutnya, Sesi diagnostik terakhir, Perlu ditinjau, Aksi."""
    return re.findall(r"<td>(.*?)</td>", baris)


def _hitung_jenis(isi: str) -> dict:
    nav = isi.split('aria-label="Saring jenis murid"', 1)[1].split("</nav>", 1)[0]
    return {label: int(angka) for label, angka in re.findall(r'>([^<]+)<span class="[^"]*">(\d+)</span>', nav)}


def _kepala(isi: str) -> str:
    return isi.split("kepala-m\"", 1)[1][:600]


def _profil(server, akun, order_id: str, tab: str = "ringkasan") -> str:
    kode, isi, _ = server.minta("/guru/murid/%s?tab=%s" % (order_id, tab), auth=akun)
    assert kode == 200, isi[:200]
    return isi


def _ganti_guru_pada(order_id: str, login: str, kini: str) -> None:
    """Ganti guru permanen untuk semua pertemuan order, dicatat pada `kini` (sama dengan cara admin)."""
    with js.buka(admin_store.BAWAAN) as kon:
        pertemuan = [int(b[0]) for b in kon.execute(
            "SELECT id FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai", (order_id,))]
    guru_izin.tetapkan_banyak(pertemuan, cara=guru_izin.CARA_GANTI_GURU, guru_id=auth.cari_akun(login)["id_akun"],
                              oleh=auth.cari_akun(AKUN_ADMIN[0])["id_akun"], kini=kini)


def _sesi_perlu(kon, siswa_id: int, seed: int) -> None:
    sesi_id = database.buat_sesi(kon, siswa_id, seed, topik=TOPIK)
    kon.execute("UPDATE sesi SET selesai='2026-11-20 10:00:00' WHERE id=?", (sesi_id,))


# --- satu tabel: Private + anak akun ------------------------------------------------------------------

def test_tabel_satu_memuat_private_mini_dan_anak_akun_tanpa_duplikat(server, dunia):
    # Sejak 7 Des 2026 Alfa (Mini Class guru A) tampil lewat profil order-nya, bukan lagi sebagai anak akun.
    tautan = _tautan(_isi(server, AKUN_A))
    assert len(tautan) == len(set(tautan)) == 4
    order_lain = set(tautan) - {_order(dunia.ord_beta), _order(dunia.ord_titipan), _anak(dunia.rumah)}
    assert len(order_lain) == 1 and next(iter(order_lain)).startswith("/guru/murid/kor_")
    assert _anak(dunia.alfa) not in tautan


def test_anak_guru_lain_tidak_muncul(server, dunia):
    tautan = _tautan(_isi(server, AKUN_B))
    assert set(tautan) == {_order(dunia.ord_delta), _anak(dunia.titipan)}
    assert _anak(dunia.rumah) not in tautan and _anak(dunia.alfa) not in tautan


def test_jenis_dan_aksi_tiap_baris(server, dunia):
    per = _per_tautan(_isi(server, AKUN_A))
    privat = _sel(per[_order(dunia.ord_beta)])
    assert len(privat) == 7 and "Private" in privat[1] and privat[6].endswith(">Buka</a>")
    anak = _sel(per[_anak(dunia.rumah)])
    assert anak[1] == S.chip("Anak saya", "biru") and anak[3] == "–" and anak[6].endswith(">Buka</a>")
    assert 'data-status=""' in per[_anak(dunia.rumah)]


def test_kolom_sesi_berikutnya_terisi_untuk_private(server, dunia):
    per = _per_tautan(_isi(server, AKUN_A))
    for order_id in (dunia.ord_beta, dunia.ord_titipan):
        assert _sel(per[_order(order_id)])[3] != "–"


def test_kolom_diagnosis_terisi_untuk_sesi_perlu(server, dunia):
    with server.buka() as kon:
        _sesi_perlu(kon, dunia.rumah, seed=601)
    per = _per_tautan(_isi(server, AKUN_A))
    rumah = _sel(per[_anak(dunia.rumah)])
    assert rumah[4] != "–" and rumah[5] == S.chip("1 sesi", "koral")
    assert _sel(per[_order(dunia.ord_beta)])[5] == "–"


def test_kolom_diagnosis_sama_dengan_pembaca_per_anak(server, dunia):
    with server.buka() as kon:
        _sesi_perlu(kon, dunia.rumah, seed=611)
        _sesi_perlu(kon, dunia.alfa, seed=612)
    ids = [dunia.rumah, dunia.alfa, dunia.beta]
    ringkas = baca.ringkasan_diagnosis(ids)
    with closing(baca._belajar_ro()) as kon:
        for sid in ids:
            assert ringkas[sid]["perlu"] == diag.jumlah_perlu_tinjauan(kon, sid)
        terbaru, _total = diag.sesi_terbaru(kon, dunia.rumah)
    assert ringkas[dunia.rumah]["terakhir"] == terbaru[0]["tanggal"]
    assert ringkas[dunia.beta] == {"terakhir": None, "perlu": 0}


# --- chip berangka dan urut ---------------------------------------------------------------------------

def test_chip_jenis_berangka_sama_dengan_baris_yang_tampil(server, dunia):
    hitung = _hitung_jenis(_isi(server, AKUN_A, "per=50"))
    assert hitung == {"Semua": 4, "Private": 2, "Mini Class": 1, "Anak saya": 3, "Perlu ditinjau": 0}
    for kode, label in JENIS_CHIP:
        query = ("jenis=%s&" % kode if kode else "") + "per=50"
        assert len(_baris(_isi(server, AKUN_A, query))) == hitung[label], label


def test_chip_perlu_ditinjau_berangka_dan_baris_sama(server, dunia):
    with server.buka() as kon:
        _sesi_perlu(kon, dunia.rumah, seed=621)
    isi = _isi(server, AKUN_A, "jenis=tinjau&per=50")
    assert _hitung_jenis(isi)["Perlu ditinjau"] == 1
    assert _tautan(isi) == [_anak(dunia.rumah)]


def test_urut_sesi_berikutnya_naik_dan_turun(server, dunia):
    naik = _tautan(_isi(server, AKUN_A, "urut=sesi&arah=naik"))
    turun = _tautan(_isi(server, AKUN_A, "urut=sesi&arah=turun"))
    privat_naik = [t for t in naik if t.startswith("/guru/murid/")]
    assert len(privat_naik) == 3  # Private beta + titipan dan Mini alfa (7 Des 2026)
    assert privat_naik.index(_order(dunia.ord_titipan)) < privat_naik.index(_order(dunia.ord_beta))  # 10.00 < 16.30
    assert [t for t in turun if t.startswith("/guru/murid/")] == privat_naik[::-1]
    assert naik[3:] == turun[3:] == [_anak(dunia.rumah)]  # tanpa sesi berikutnya: di akhir


def test_urut_bawaan_sama_dengan_naik_dan_tautan_header_membalik(server, dunia):
    isi = _isi(server, AKUN_A)
    assert _tautan(isi) == _tautan(_isi(server, AKUN_A, "urut=sesi&arah=naik"))
    assert "urut=sesi&amp;arah=turun" in isi


@pytest.mark.parametrize("query", ["urut=xyz&arah=abc", "urut=sesi&arah=xyz", "arah=turun", "urut=%3Cscript%3E"])
def test_nilai_urut_asing_memakai_urutan_bawaan(server, dunia, query):
    assert _tautan(_isi(server, AKUN_A, query)) == _tautan(_isi(server, AKUN_A))


# --- status profil murid (T4d-3) ----------------------------------------------------------------------

@pytest.mark.parametrize("baru,sisa,total,harap", [
    (True, 5, 8, "baru_pindahan"),
    (True, 0, 0, "baru_pindahan"),
    (False, 2, 8, "hampir_selesai"),
    (False, 1, 8, "hampir_selesai"),
    (False, 3, 8, "aktif"),
    (False, 0, 0, "aktif"),
])
def test_tentukan_status_per_kasus(baru, sisa, total, harap):
    assert baca.tentukan_status(baru, sisa, total) == harap


def test_order_baru_dari_akses_pertama_sama_di_daftar_dan_kepala(server, dunia):
    isi = _isi(server, AKUN_A)
    assert 'data-status="baru_pindahan"' in _per_tautan(isi)[_order(dunia.ord_beta)]
    label = guru_v2_pages._STATUS_LABEL["baru_pindahan"]
    assert label in _kepala(_profil(server, AKUN_A, dunia.ord_beta))


def test_akses_lama_menjadi_aktif_di_daftar_dan_kepala(server, dunia, jam):
    jam.nilai = JAM_LEWAT_14_HARI
    isi = _isi(server, AKUN_A)
    assert 'data-status="aktif"' in _per_tautan(isi)[_order(dunia.ord_beta)]
    kepala = _kepala(_profil(server, AKUN_A, dunia.ord_beta))
    assert guru_v2_pages._STATUS_LABEL["aktif"] in kepala and "Baru" not in kepala


def test_pindahan_mengalahkan_akses_lama(server, dunia, jam):
    jam.nilai = JAM_LEWAT_14_HARI
    _ganti_guru_pada(dunia.ord_delta, LOGIN_A, JAM_LEWAT_14_HARI)
    isi = _isi(server, AKUN_A)
    assert 'data-status="baru_pindahan"' in _per_tautan(isi)[_order(dunia.ord_delta)]
    label = guru_v2_pages._STATUS_LABEL["baru_pindahan"]
    assert label in _kepala(_profil(server, AKUN_A, dunia.ord_delta))


def test_ubin_mulai_ikut_dari_order_pertama(server, dunia):
    with js.buka(admin_store.BAWAAN) as kon:
        dibuat = kon.execute("SELECT dibuat FROM kelas_order WHERE id=?", (dunia.ord_beta,)).fetchone()[0]
    isi = _profil(server, AKUN_A, dunia.ord_beta)
    assert "mulai ikut Jagomat" in isi
    tanggal = guru_murid_pages._pendek(dibuat[:19]).rsplit(" ", 1)[0]
    assert "<b>%s</b><span>mulai ikut Jagomat</span>" % tanggal in isi
