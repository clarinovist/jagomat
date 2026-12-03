"""Daftar sesi Panel Guru v2 (T4a-3): skor, keterangan cara, aksi per status, menu Cetak, dan laci Hapus.

Data sintetis dari fixture `dunia` (`test_guru_anak_v2`), lewat HTTP sungguhan. Mutasi `_boleh_hapus` dijalankan pada
salinan source terisolasi (`harian_mutasi_kit.uji_mutasi`), tanpa menyentuh workspace.
"""
from __future__ import annotations

from pathlib import Path

import database
import guru_diagnosis_baca as diag
import presentation_lock
import share_links
import guru_v2_shell as S
from cek_http_kit import AKUN_A, jumlah, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from harian_mutasi_kit import uji_mutasi
from test_guru_anak_v2 import _jalur, berkas_ekstra, dunia, v2_hidup  # noqa: F401

TOPIK = "pola-bilangan"
BERKAS_TES = "test_guru_diagnosis_baris.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", "test_guru_anak_v2.py", BERKAS_TES)
TES_BUKTI = "test_sesi_terkonfirmasi_tanpa_laci_hapus_dan_post_hapus_ditolak_tanpa_efek"
KALIMAT_BUKTI = "Sudah jadi bukti belajar, jadi tidak bisa dihapus."


def _isi_tab(server, siswa_id: int) -> str:
    kode, isi, _ = server.minta(_jalur(siswa_id) + "?tab=diagnosis", auth=AKUN_A)
    assert kode == 200, isi[:200]
    return isi


def _baris(isi: str, sid: int) -> str:
    """HTML satu baris sesi, dari pembuka `<li id="sesi-N"` sampai `</li>` penutup baris itu."""
    awal = isi.index('<li id="sesi-%d"' % sid)
    return isi[awal:isi.index("</li>", awal)]


def _sesi_uji(kon, siswa_id: int, *, seed: int) -> int:
    return database.buat_sesi(kon, siswa_id, seed, topik=TOPIK)


def _sesi_selesai(kon, siswa_id: int, kode_per_butir, *, seed: int, dikonfirmasi: bool = False) -> int:
    """Sesi terkirim dengan satu butir per kode (None = benar); opsional dikonfirmasi guru."""
    urutan = tuple("deret_aritmetika" for _ in kode_per_butir)
    sesi_id = database.buat_sesi_dari_urutan(kon, siswa_id, seed, urutan, level="P3")
    for butir, kode in zip(database.isi_sesi(kon, sesi_id), kode_per_butir):
        jid = database.simpan_jawaban(kon, butir["sesi_soal_id"], butir["kunci"], "cara contoh")
        database.simpan_diagnosis(kon, jid, kode is None, kode, kode)
    database.tandai_selesai(kon, sesi_id)
    if dikonfirmasi:
        database.konfirmasi_hasil(kon, sesi_id, "guru")
    return sesi_id


def _tinjauan_draf(kon, sesi_id: int) -> None:
    butir = database.isi_sesi(kon, sesi_id)[0]
    kon.execute("INSERT INTO tinjauan_guru(sesi_soal_id,revisi,pemahaman,guru) VALUES (?,1,'bisa_menjelaskan','guru')",
                (butir["sesi_soal_id"],))


def test_baris_sesi_selesai_menampilkan_skor_jenis_dan_cara_dari_akun(server, dunia):
    with server.buka() as kon:
        sid = _sesi_selesai(kon, dunia.rumah, (None, "K"), seed=601)
    baris = _baris(_isi_tab(server, dunia.rumah), sid)
    assert '<span class="%ssr-skor">1/2</span>' % S.P in baris
    assert "Diagnostik · " in baris and "Mode Diagnosa" not in baris
    assert "Perlu ditinjau" in baris
    assert "dari akun" in baris and "tautan sekali pakai" not in baris


def test_baris_sesi_belum_selesai_tanpa_skor(server, dunia):
    with server.buka() as kon:
        sid = _sesi_uji(kon, dunia.rumah, seed=602)
    baris = _baris(_isi_tab(server, dunia.rumah), sid)
    assert '<span class="%ssr-skor">–</span>' % S.P in baris


def test_waktu_sesi_memakai_tanggal_dan_jam_mulai_bila_tercatat(server, dunia):
    with server.buka() as kon:
        sid = _sesi_uji(kon, dunia.rumah, seed=603)
        kon.execute("UPDATE sesi SET tanggal='2026-11-10', mulai='2026-11-10 19:10:00' WHERE id=?", (sid,))
    baris = _baris(_isi_tab(server, dunia.rumah), sid)
    assert "dibuat Selasa, 10 Nov 19.10" in baris


def test_keterangan_cara_tautan_sekali_pakai_dan_lembar_cetak(server, dunia):
    with server.buka() as kon:
        tautan = _sesi_uji(kon, dunia.rumah, seed=604)
        share_links.buat(kon, tautan)
        cetak = _sesi_uji(kon, dunia.rumah, seed=605)
        presentation_lock.bekukan_penyajian(kon, cetak)
    isi = _isi_tab(server, dunia.rumah)
    assert "tautan sekali pakai" in _baris(isi, tautan)
    assert 'title="Tautan berlaku 12 jam"' in _baris(isi, tautan)
    assert "lembar cetak" in _baris(isi, cetak)


def test_aksi_utama_mengikuti_status_tinjau_lanjut_tinjau_dan_lihat(server, dunia):
    with server.buka() as kon:
        perlu = _sesi_selesai(kon, dunia.rumah, (None, "K"), seed=611)
        draf = _sesi_selesai(kon, dunia.rumah, (None, "K"), seed=612)
        _tinjauan_draf(kon, draf)
        konfirmasi = _sesi_selesai(kon, dunia.rumah, (None, "K"), seed=613, dikonfirmasi=True)
    isi = _isi_tab(server, dunia.rumah)
    assert ">Tinjau</a>" in _baris(isi, perlu)
    assert ">Lanjut tinjau</a>" in _baris(isi, draf) and ">Tinjau</a>" not in _baris(isi, draf)
    assert ">Lihat</a>" in _baris(isi, konfirmasi) and ">Tinjau</a>" not in _baris(isi, konfirmasi)


def test_menu_cetak_memuat_lembar_soal_dan_lembar_penilaian(server, dunia):
    with server.buka() as kon:
        sid = _sesi_uji(kon, dunia.rumah, seed=621)
    baris = _baris(_isi_tab(server, dunia.rumah), sid)
    assert 'href="/lembar/%d"' % sid in baris and ">Lembar soal</a>" in baris
    assert 'href="/lembar/%d/penilaian"' % sid in baris and ">Lembar penilaian</a>" in baris
    assert "Lembar kunci" not in baris
    assert "/sesi/%d/cetak" % sid not in baris


def test_laci_hapus_menyebut_jumlah_jawaban_dan_foto_sesi(server, dunia):
    with server.buka() as kon:
        sid = _sesi_uji(kon, dunia.rumah, seed=641)
        for butir in database.isi_sesi(kon, sid)[:2]:
            database.simpan_jawaban(kon, butir["sesi_soal_id"], butir["kunci"], "cara contoh")
        kon.execute("INSERT INTO lampiran(sesi_id, nama_berkas) VALUES (?, ?)", (sid, "coretan-uji.jpg"))
    baris = _baris(_isi_tab(server, dunia.rumah), sid)
    assert "2 jawaban dan 1 foto ikut terhapus dan tidak bisa dikembalikan." in baris
    assert "<b>Hapus sesi " in baris
    assert 'href="/sesi/%d/hapus"' % sid in baris and ">Hapus sesi</a>" in baris


def test_sesi_terkonfirmasi_tanpa_laci_hapus_dan_post_hapus_ditolak_tanpa_efek(server, dunia):
    with server.buka() as kon:
        sid = _sesi_selesai(kon, dunia.rumah, (None, "K"), seed=651, dikonfirmasi=True)
    baris = _baris(_isi_tab(server, dunia.rumah), sid)
    assert 'href="/sesi/%d/hapus"' % sid not in baris and ">Hapus</label>" not in baris
    assert KALIMAT_BUKTI in baris
    sebelum = jumlah(server, "sesi")
    kode, _isi, _header = minta_mentah(server, "/sesi/%d/hapus" % sid, akun=AKUN_A, data={"konfirmasi": "1"})
    assert kode == 409
    assert jumlah(server, "sesi") == sebelum
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi WHERE id = ?", (sid,)).fetchone()[0] == 1


def test_sesi_dibatalkan_tanpa_laci_hapus_dan_tanpa_kalimat_bukti(server, dunia):
    with server.buka() as kon:
        sid = _sesi_uji(kon, dunia.rumah, seed=661)
        kon.execute("UPDATE sesi SET dibatalkan='2026-11-20 09:00:00' WHERE id=?", (sid,))
    baris = _baris(_isi_tab(server, dunia.rumah), sid)
    assert 'href="/sesi/%d/hapus"' % sid not in baris and ">Hapus</label>" not in baris
    assert KALIMAT_BUKTI not in baris


def test_sesi_terpandu_dan_dibatalkan_tidak_boleh_hapus_dan_tidak_bukti(server, dunia):
    terpandu = {"putaran_id": 7, "tujuan": "intervensi", "dibatalkan": None, "fingerprint_terakhir": None}
    terkonfirmasi_terpandu = {**terpandu, "fingerprint_terakhir": "fp"}
    dibatalkan = {"putaran_id": None, "tujuan": "bebas", "dibatalkan": "2026-11-20 09:00:00", "fingerprint_terakhir": None}
    for baris in (terpandu, terkonfirmasi_terpandu, dibatalkan):
        assert not diag._boleh_hapus(baris)
        assert not diag._bukti_belajar(baris)


def test_fokus_bernomor_dengan_batas_di_judul_dan_penjelas_di_bawah_daftar(server, dunia, monkeypatch):
    fokus = [{"kunci": ("deret_aritmetika", "K", None), "sesi": 2},
             {"kunci": ("deret_aritmetika", "H", None), "sesi": 3}]
    monkeypatch.setattr(diag, "fokus_putaran", lambda kon, siswa_id: (fokus, True))
    isi = _isi_tab(server, dunia.rumah)
    daftar = isi.index('<ol class="%surut">' % S.P)
    assert isi.index("Fokus putaran ini") < isi.index("maks. 2") < daftar
    assert isi.index("Fokus diambil dari kode K atau H") > daftar
    assert '<span class="%sn">1</span>' % S.P in isi and '<span class="%sn">2</span>' % S.P in isi
    assert "Muncul di 2 sesi dikonfirmasi" in isi and "Muncul di 3 sesi dikonfirmasi" in isi


def test_mutasi_boleh_hapus_selalu_benar_membuat_tes_bukti_merah(tmp_path):
    lama = ('    return (baris["dibatalkan"] is None and not _terpandu(baris) and baris["fingerprint_terakhir"] is None\n'
            '            and not dilindungi)')
    uji_mutasi(tmp_path, "guru_diagnosis_baca.py", [(lama, "    return True")], BERKAS_TES, TES_BUKTI, SALIN_TES)


def test_sesi_dilindungi_guard_post_tanpa_fingerprint_tetap_tanpa_hapus_dan_jadi_bukti():
    """Guard POST hapus (409) juga memakai bukti_fokus/kejadian_belajar; tampilan mengikuti guard yang sama."""
    bebas = {"putaran_id": None, "tujuan": "bebas", "dibatalkan": None, "fingerprint_terakhir": None}
    assert diag._boleh_hapus(bebas) and not diag._bukti_belajar(bebas)
    assert not diag._boleh_hapus(bebas, True) and diag._bukti_belajar(bebas, True)


def test_ringkasan_per_sesi_menandai_sesi_dengan_konfirmasi_sebagai_dilindungi(server, dunia):
    with server.buka() as kon:
        polos = _sesi_uji(kon, dunia.rumah, seed=671)
        terkonfirmasi = _sesi_selesai(kon, dunia.rumah, (None, "K"), seed=672, dikonfirmasi=True)
        ringkas = diag._ringkasan_per_sesi(kon, [polos, terkonfirmasi])
    assert ringkas[polos]["dilindungi"] is False
    assert ringkas[terkonfirmasi]["dilindungi"] is True
