"""Belajar jenis soal lewat HTTP sungguhan (ServerUji): gerbang, palang murid, alur 5 soal, dan tidak ada tulis ke sesi lomba.

Waktu literal (T0 = 1_800_000_000). Data sepenuhnya sintetis di tmp_path.
"""
import datetime
import html
import random
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_assignment_store  # noqa: E402
import contest_bank  # noqa: E402
import contest_belajar as B  # noqa: E402
import contest_belajar_selesai as BS  # noqa: E402
import contest_contoh as CC  # noqa: E402
import contest_core as C  # noqa: E402
import contest_event as CE  # noqa: E402
import contest_http  # noqa: E402
import contest_store as T  # noqa: E402
import database  # noqa: E402
import pengaturan_les  # noqa: E402
from http_test_kit import SANDI_MURID, ServerUji, _basic  # noqa: E402

T0 = 1_800_000_000
HARI = CC.hari_contoh(T0)
MURID = ("feby", SANDI_MURID)
DASAR = "/murid/lomba/belajar"
POOL = contest_bank.pool(C.BANK_LEVEL_1)
PG_T = next(t for t in POOL if t.jenis == C.JENIS_PG)
ISIAN_T = next(t for t in POOL if t.jenis == C.JENIS_ISIAN)
LUAR_POOL = next(t for t in contest_bank.pool(C.BANK_LEVEL_2) if t.id not in {x.id for x in POOL})
RUJUKAN_POST = "/murid/lomba/sesi/999999/jawab"
ISIAN_RUJUKAN = {"no": "1", "jawaban": "A"}


class _Jam:
    def __init__(self, awal):
        self.t = awal

    def __call__(self):
        return self.t


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Hasil:
    def __init__(self, kode, isi, header):
        self.kode, self.isi = kode, isi
        self.header = {k.lower(): v for k, v in header.items()}

    @property
    def lokasi(self):
        return self.header.get("location")

    @property
    def teks(self):
        return self.isi.decode("utf-8", "replace")


def _minta(uji, jalur, *, auth_=MURID, data=None):
    isi = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(uji.alamat + jalur, data=isi, method="POST" if isi is not None else "GET")
    if isi is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    if auth_:
        req.add_header("Authorization", _basic(*auth_))
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return Hasil(r.status, r.read(), dict(r.headers))
    except urllib.error.HTTPError as e:
        return Hasil(e.code, e.read(), dict(e.headers))


@pytest.fixture
def jam(monkeypatch):
    jam_uji = _Jam(T0)
    monkeypatch.setattr(contest_http, "_sekarang", jam_uji)
    return jam_uji


@pytest.fixture
def server(tmp_path, monkeypatch, jam):
    monkeypatch.setenv("OSN_LOMBA", "1")
    uji = ServerUji(tmp_path, monkeypatch)
    try:
        with uji.buka() as kon:
            uji.anak = database.tambah_siswa(kon, "feby", pemilik="guru")
            _tugaskan(kon, uji.anak, aktif=True)
        yield uji
    finally:
        uji.berhenti()


def _tugaskan(kon, anak, aktif):
    contest_assignment_store.atur(kon, anak, aktif=aktif, target_harian=None, tampil_hitung_mundur=None,
                                  durasi_latihan_detik=None, durasi_simulasi_detik=None,
                                  tanggal_lomba=datetime.date(2026, 12, 20), nama_lomba=None,
                                  sekarang=T0, oleh="guru-uji")


def _nyalakan(uji):
    with uji.buka() as kon:
        pengaturan_les.simpan(kon, {B.KUNCI_SAKELAR: "1"}, "uji", "2026-12-16 10:00:00")


@pytest.fixture
def hidup(server):
    _nyalakan(server)
    return server


def _tabel_ada(uji, nama):
    with uji.buka() as kon:
        return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone() is not None


def _hitung(uji, nama):
    with uji.buka() as kon:
        return kon.execute(f"SELECT COUNT(*) FROM {nama}").fetchone()[0]


SIDIK_ASAL = "0" * B.PANJANG_SIDIK       # bentuknya sah, isinya tidak cocok dengan soal mana pun


def _bentuk_404(hasil):
    return hasil.kode, hasil.isi


def _soal(uji, template, putaran=0):
    """Lima soal yang seharusnya tampil (dihitung ulang dengan fungsi domain, dari DB tes)."""
    with uji.buka() as kon:
        siap = B.siapkan_jenis(kon, uji.anak, template, HARI)
    return B.rakit_putaran(template, uji.anak, HARI, putaran, siap.larangan)


def _href(alamat):
    return html.escape(alamat, quote=True)


def _alamat_soal(template, putaran, nomor):
    return f"{DASAR}/soal?t={template.id}&p={putaran}&n={nomor}"


def _jawab(uji, template, putaran, nomor, jawaban, **tambahan):
    if "s" not in tambahan:                 # sidik soal yang sedang tampil, seperti form sungguhan
        butir = _soal(uji, template, putaran)
        tambahan["s"] = B.sidik(butir[nomor - 1]) if butir else SIDIK_ASAL
    return _minta(uji, f"{DASAR}/jawab", data={"t": template.id, "p": str(putaran), "n": str(nomor),
                                                 "jawaban": jawaban, **tambahan})


def _benar(butir):
    return butir.huruf_kunci if butir.soal.jenis == C.JENIS_PG else butir.soal.kunci


def _salah(butir):
    if butir.soal.jenis == C.JENIS_PG:
        return next(h for h in C.huruf_pilihan(len(butir.pilihan)) if h != butir.huruf_kunci)
    return str(int(butir.soal.kunci) + 1)


def _mulai_sesi_berjalan(uji):
    with uji.buka() as kon:
        return T.mulai_atau_lanjut(kon, uji.anak, T0, paket_id=CE.id_bawaan(kon), seed=5).id


def _rute_semua(template):
    return [f"{DASAR}", f"{DASAR}/jenis?t={template.id}", _alamat_soal(template, 0, 1), f"{DASAR}/selesai?t={template.id}&p=0"]


# ---------- gerbang (guard a) ----------

def test_semua_rute_404_identik_saat_sakelar_mati_dan_tanpa_tulis(server):
    sebelum = (_hitung(server, "lomba_sesi"), _hitung(server, "lomba_soal"))
    rujukan_get = _bentuk_404(_minta(server, "/murid/tidak-ada"))
    rujukan_post = _bentuk_404(_minta(server, RUJUKAN_POST, data=ISIAN_RUJUKAN))
    for jalur in _rute_semua(PG_T):
        assert _bentuk_404(_minta(server, jalur)) == rujukan_get, jalur
    assert _bentuk_404(_jawab(server, PG_T, 0, 5, "A")) == rujukan_post
    assert (_hitung(server, "lomba_sesi"), _hitung(server, "lomba_soal")) == sebelum
    assert not _tabel_ada(server, BS.TABEL)


def test_anak_tanpa_hak_mode_lomba_404_identik_dan_tanpa_tulis(hidup):
    with hidup.buka() as kon:
        _tugaskan(kon, hidup.anak, aktif=False)
    rujukan_get = _bentuk_404(_minta(hidup, "/murid/tidak-ada"))
    rujukan_post = _bentuk_404(_minta(hidup, RUJUKAN_POST, data=ISIAN_RUJUKAN))
    for jalur in _rute_semua(PG_T):
        assert _bentuk_404(_minta(hidup, jalur)) == rujukan_get, jalur
    assert _bentuk_404(_jawab(hidup, PG_T, 0, 5, "A")) == rujukan_post
    assert not _tabel_ada(hidup, BS.TABEL)


def test_jenis_di_luar_pool_event_404_identik_tanpa_tulis(hidup):
    rujukan_get = _bentuk_404(_minta(hidup, "/murid/tidak-ada"))
    rujukan_post = _bentuk_404(_minta(hidup, RUJUKAN_POST, data=ISIAN_RUJUKAN))
    for jalur in _rute_semua(LUAR_POOL)[1:]:
        assert _bentuk_404(_minta(hidup, jalur)) == rujukan_get, jalur
    assert _bentuk_404(_jawab(hidup, LUAR_POOL, 0, 5, "A")) == rujukan_post
    assert not _tabel_ada(hidup, BS.TABEL)


@pytest.mark.parametrize("jalur", [
    f"{DASAR}/jenis", f"{DASAR}/jenis?t=", f"{DASAR}/jenis?t=tidak_ada", f"{DASAR}/jenis?t=a&t=b",
    f"{DASAR}/soal?t={PG_T.id}&p=0", f"{DASAR}/soal?t={PG_T.id}&n=1", f"{DASAR}/soal?t={PG_T.id}&p=0&n=0",
    f"{DASAR}/soal?t={PG_T.id}&p=0&n=6", f"{DASAR}/soal?t={PG_T.id}&p=100&n=1", f"{DASAR}/soal?t={PG_T.id}&p=-1&n=1",
    f"{DASAR}/soal?t={PG_T.id}&p=abc&n=1", f"{DASAR}/soal?t={PG_T.id}&p=0&n=1&n=2", f"{DASAR}/soal?t={PG_T.id}&p=0&n=01",
    f"{DASAR}/selesai?t={PG_T.id}", f"{DASAR}/selesai?t={PG_T.id}&p=100", f"{DASAR}/belum", f"{DASAR}/jenis/x",
])
def test_parameter_get_tidak_sah_404_identik_tanpa_tulis(hidup, jalur):
    assert _bentuk_404(_minta(hidup, jalur)) == _bentuk_404(_minta(hidup, "/murid/tidak-ada"))
    assert not _tabel_ada(hidup, BS.TABEL)


@pytest.mark.parametrize("isian", [
    {"t": PG_T.id, "p": "0", "n": "5"},                                         # tanpa jawaban
    {"t": PG_T.id, "p": "0", "n": "6", "jawaban": "A"}, {"t": PG_T.id, "p": "100", "n": "5", "jawaban": "A"},
    {"t": PG_T.id, "p": "0", "n": "0", "jawaban": "A"}, {"t": "tidak_ada", "p": "0", "n": "5", "jawaban": "A"},
    {"p": "0", "n": "5", "jawaban": "A"}, {"t": PG_T.id, "n": "5", "jawaban": "A"}, {"t": PG_T.id, "p": "0", "jawaban": "A"},
    {"t": PG_T.id, "p": "x", "n": "5", "jawaban": "A"},
])
def test_isian_post_tidak_sah_404_identik_tanpa_tulis(hidup, isian):
    hasil = _minta(hidup, f"{DASAR}/jawab", data={"s": SIDIK_ASAL, **isian})
    assert _bentuk_404(hasil) == _bentuk_404(_minta(hidup, RUJUKAN_POST, data=ISIAN_RUJUKAN))
    assert not _tabel_ada(hidup, BS.TABEL)


@pytest.mark.parametrize("sidik", [None, "", "xyz", "0" * (B.PANJANG_SIDIK - 1), "G" * B.PANJANG_SIDIK])
def test_sidik_hilang_atau_bentuknya_salah_404_identik_tanpa_tulis(hidup, sidik):
    isian = {"t": PG_T.id, "p": "0", "n": "5", "jawaban": _benar(_soal(hidup, PG_T)[4])}
    if sidik is not None:
        isian["s"] = sidik
    hasil = _minta(hidup, f"{DASAR}/jawab", data=isian)
    assert _bentuk_404(hasil) == _bentuk_404(_minta(hidup, RUJUKAN_POST, data=ISIAN_RUJUKAN))
    assert not _tabel_ada(hidup, BS.TABEL)


def test_layar_basi_tidak_dinilai_dialihkan_ke_soal_terkini_tanpa_tulis(hidup):
    """Sidik soal lain (hari berganti / soal tersimpan bertambah): jawaban tidak dinilai, tanda Sudah tidak ditulis."""
    butir = _soal(hidup, PG_T)
    hasil = _jawab(hidup, PG_T, 0, 5, _benar(butir[4]), s=B.sidik(butir[0]))
    assert hasil.kode == 303 and hasil.lokasi.endswith(f"{DASAR}/soal?t={PG_T.id}&p=0&n=5")
    assert "Benar" not in hasil.teks and not _tabel_ada(hidup, BS.TABEL)
    assert f'name="s" value="{B.sidik(butir[4])}"' in _minta(hidup, _alamat_soal(PG_T, 0, 5)).teks


def test_huruf_di_luar_pilihan_404_tanpa_tulis(hidup):
    hasil = _jawab(hidup, PG_T, 0, 5, "Z")
    assert _bentuk_404(hasil) == _bentuk_404(_minta(hidup, RUJUKAN_POST, data=ISIAN_RUJUKAN))
    assert not _tabel_ada(hidup, BS.TABEL)


def test_metode_salah_untuk_rute_belajar_tidak_dikenali(hidup):
    assert _bentuk_404(_minta(hidup, f"{DASAR}/jawab")) == _bentuk_404(_minta(hidup, "/murid/tidak-ada"))


def test_belum_masuk_dialihkan_ke_masuk(hidup):
    hasil = _minta(hidup, DASAR, auth_=None)
    assert hasil.kode == 303 and "masuk" in hasil.lokasi


# ---------- layar ----------

def test_awal_menampilkan_tombol_hanya_bila_sakelar_hidup(server):
    assert DASAR not in _minta(server, "/murid/lomba").teks
    _nyalakan(server)
    awal = _minta(server, "/murid/lomba").teks
    assert f'href="{DASAR}"' in awal and "Belajar jenis soal" in awal


def test_daftar_memuat_semua_jenis_pool_urut_dan_tanda_sudah(hidup):
    hasil = _minta(hidup, DASAR)
    assert hasil.kode == 200 and "Mau belajar yang mana?" in hasil.teks
    for template in POOL:
        assert f'href="{DASAR}/jenis?t={template.id}"' in hasil.teks, template.id
    urutan = [urut.group(1) for urut in re.finditer(r'href="/murid/lomba/belajar/jenis\?t=([a-z0-9_]+)"', hasil.teks)]
    assert urutan == [t.id for t in B.urut_jenis(POOL)]
    assert "Sudah" not in hasil.teks
    with hidup.buka() as kon:
        BS.tandai(kon, hidup.anak, CE.id_bawaan(kon), PG_T.id, T0)
    sesudah = _minta(hidup, DASAR).teks
    assert sesudah.count('class="belajar-sudah"') == 1
    assert f'{html.escape(B.nama_jenis(PG_T.id))}</span><span class="belajar-sudah">Sudah' in sesudah


def test_contoh_menampilkan_soal_langkah_jawaban_dan_satu_tombol_mulai(hidup):
    hasil = _minta(hidup, f"{DASAR}/jenis?t={PG_T.id}")
    contoh = CC.contoh_soal(PG_T.id, hidup.anak, HARI, frozenset())
    assert hasil.kode == 200 and html.escape(contoh.teks) in hasil.teks
    assert "Jawaban:" in hasil.teks and html.escape(contoh.pembahasan[0]) in hasil.teks
    assert hasil.teks.count("Coba 5 soal") == 1 and f'href="{_href(_alamat_soal(PG_T, 0, 1))}"' in hasil.teks


def test_soal_get_tanpa_kunci_tanpa_langkah_tanpa_timer(hidup):
    for template in (PG_T, ISIAN_T):
        butir = _soal(hidup, template)
        for nomor in range(1, 6):
            hasil = _minta(hidup, _alamat_soal(template, 0, nomor))
            assert hasil.kode == 200 and f"Soal {nomor} dari 5" in hasil.teks
            assert html.escape(butir[nomor - 1].soal.teks) in hasil.teks
            assert "Jawaban:" not in hasil.teks and 'id="timer"' not in hasil.teks
            assert html.escape(butir[nomor - 1].soal.pembahasan[0]) not in hasil.teks
            assert 'name="t"' in hasil.teks and 'name="p"' in hasil.teks and 'name="n"' in hasil.teks
            assert "ikut tersimpan" not in hasil.teks                # petunjuk sesi lomba tidak berlaku di Belajar


def test_halaman_bergambar_tanpa_atribut_data_di_soal_umpan_dan_contoh(hidup):
    bergambar = next(t for t in POOL if t.id == "bgn_benda_ruang")
    halaman = [_minta(hidup, _alamat_soal(bergambar, 0, n)).teks for n in range(1, 6)]
    halaman.append(_minta(hidup, f"{DASAR}/jenis?t={bergambar.id}").teks)
    halaman += [_jawab(hidup, bergambar, 0, n, "A").teks for n in range(1, 6)]
    assert any("<svg" in h for h in halaman)
    assert not any(" data-" in re.sub(r'data-(tersimpan)="[^"]*"', "", h) for h in halaman)


def test_pg_menampilkan_pilihan_sesuai_urutan_perakit(hidup):
    butir = _soal(hidup, PG_T)[0]
    hasil = _minta(hidup, _alamat_soal(PG_T, 0, 1))
    letak = []
    for i, (huruf, teks) in enumerate(zip(C.huruf_pilihan(len(butir.pilihan)), butir.pilihan)):
        assert f'name="jawaban" value="{huruf}"' in hasil.teks
        isi = butir.gambar_pilihan[i] or html.escape(teks)       # pilihan bergambar tampil sebagai SVG-nya
        assert isi in hasil.teks
        letak.append(hasil.teks.index(f'name="jawaban" value="{huruf}"'))
    assert letak == sorted(letak)


def test_jawaban_benar_menampilkan_benar_dan_langkah(hidup):
    for template in (PG_T, ISIAN_T):
        butir = _soal(hidup, template)[0]
        hasil = _jawab(hidup, template, 0, 1, _benar(butir))
        assert hasil.kode == 200 and "Benar!" in hasil.teks and "Belum tepat" not in hasil.teks
        assert html.escape(butir.soal.pembahasan[0]) in hasil.teks
        assert f'href="{_href(_alamat_soal(template, 0, 2))}">Soal berikutnya</a>' in hasil.teks


def test_jawaban_salah_menyebut_jawaban_yang_benar_dan_langkah(hidup):
    for template in (PG_T, ISIAN_T):
        butir = _soal(hidup, template)[1]
        hasil = _jawab(hidup, template, 0, 2, _salah(butir))
        assert hasil.kode == 200 and "Belum tepat. Jawabannya" in hasil.teks and "Benar!" not in hasil.teks
        kunci = butir.huruf_kunci if butir.soal.jenis == C.JENIS_PG else butir.soal.kunci
        assert f"Jawabannya {html.escape(kunci)}" in hasil.teks
        assert html.escape(butir.soal.pembahasan[0]) in hasil.teks


def test_jawaban_diperiksa_terhadap_soal_buatan_server_bukan_kiriman_klien(hidup):
    butir = _soal(hidup, ISIAN_T)[0]
    hasil = _jawab(hidup, ISIAN_T, 0, 1, _salah(butir), kunci=butir.soal.kunci, benar="1", siswa_id="999")
    assert "Belum tepat" in hasil.teks


def test_isian_bukan_angka_menampilkan_soal_lagi_dengan_pesan_tanpa_tulis(hidup):
    hasil = _jawab(hidup, ISIAN_T, 0, 5, "abc")
    assert hasil.kode == 200 and "Tulis angkanya saja" in hasil.teks and "Soal 5 dari 5" in hasil.teks
    assert not _tabel_ada(hidup, BS.TABEL)


def test_soal_kelima_menulis_tanda_sudah_idempoten_dan_selain_itu_tidak_menulis(hidup):
    for nomor in range(1, 5):
        _jawab(hidup, PG_T, 0, nomor, _benar(_soal(hidup, PG_T)[nomor - 1]))
    assert not _tabel_ada(hidup, BS.TABEL)                                   # soal 1-4 tidak menulis apa pun
    butir = _soal(hidup, PG_T)[4]
    pertama = _jawab(hidup, PG_T, 0, 5, _salah(butir), siswa_id="999")
    assert f'href="{_href(f"{DASAR}/selesai?t={PG_T.id}&p=0")}">Selesai</a>' in pertama.teks
    _jawab(hidup, PG_T, 0, 5, _benar(butir))                                  # kirim ulang: tidak menggandakan
    with hidup.buka() as kon:
        baris = kon.execute("SELECT siswa_id, paket_id, template_id FROM lomba_belajar_selesai").fetchall()
        assert [tuple(b) for b in baris] == [(hidup.anak, CE.id_bawaan(kon), PG_T.id)]   # siswa_id dari sesi, bukan isian


def test_layar_selesai_menawarkan_coba_lagi_putaran_berikutnya_dan_pilih_jenis_lain(hidup):
    hasil = _minta(hidup, f"{DASAR}/selesai?t={PG_T.id}&p=3")
    assert hasil.kode == 200 and "Coba lagi" in hasil.teks and "Pilih jenis lain" in hasil.teks
    assert f'href="{_href(_alamat_soal(PG_T, 4, 1))}"' in hasil.teks
    terakhir = _minta(hidup, f"{DASAR}/selesai?t={PG_T.id}&p=99")
    assert terakhir.kode == 200 and "Coba lagi" not in terakhir.teks


def test_putaran_baru_memberi_soal_baru_di_halaman(hidup):
    lama, baru = _soal(hidup, ISIAN_T, 0)[0], _soal(hidup, ISIAN_T, 1)[0]
    assert C.tanda_tangan(lama.soal) != C.tanda_tangan(baru.soal)
    halaman_baru = _minta(hidup, _alamat_soal(ISIAN_T, 1, 1)).teks
    assert html.escape(baru.soal.teks) in halaman_baru


# ---------- guard b: sesi berjalan ----------

def test_sesi_berjalan_menolak_semua_rute_belajar_dengan_alihan_tanpa_isi_dan_tanpa_tulis(hidup):
    _mulai_sesi_berjalan(hidup)
    for jalur in _rute_semua(PG_T):
        hasil = _minta(hidup, jalur)
        assert (hasil.kode, hasil.lokasi, hasil.isi) == (303, "/murid/lomba", b""), jalur
    butir = _soal(hidup, PG_T)[4]
    hasil = _jawab(hidup, PG_T, 0, 5, _benar(butir))
    assert (hasil.kode, hasil.lokasi, hasil.isi) == (303, "/murid/lomba", b"")
    assert not _tabel_ada(hidup, BS.TABEL)


def test_tombol_belajar_hilang_saat_sesi_berjalan(hidup):
    _mulai_sesi_berjalan(hidup)
    awal = _minta(hidup, "/murid/lomba").teks
    assert "Lanjutkan" in awal and DASAR not in awal


def test_belajar_terbuka_lagi_setelah_sesi_dikumpulkan(hidup):
    sesi_id = _mulai_sesi_berjalan(hidup)
    assert _minta(hidup, DASAR).kode == 303
    with hidup.buka() as kon:
        T.kumpulkan(kon, hidup.anak, sesi_id, T0 + 10)
    assert _minta(hidup, DASAR).kode == 200


# ---------- guard c: soal tersimpan anak ----------

def _samakan(uji, template, soal_belajar):
    """Selesaikan satu sesi anak lalu jadikan salah satu soal tersimpannya identik dengan `soal_belajar`."""
    with uji.buka() as kon:
        sesi = T.mulai_atau_lanjut(kon, uji.anak, T0, paket_id=CE.id_bawaan(kon), seed=21)
        T.kumpulkan(kon, uji.anak, sesi.id, T0 + 1)
        kon.execute("UPDATE lomba_soal SET template_id = ?, parameter = ?, tanda_tangan = ? WHERE sesi_id = ? AND nomor = 1",
                    (soal_belajar.template_id, soal_belajar.parameter, C.tanda_tangan(soal_belajar), sesi.id))


def _template_dengan_percobaan_berbeda():
    """Jenis yang soal percobaan pertama dan keduanya punya teks berbeda (supaya halaman bisa membedakannya)."""
    for template in POOL:
        awal = B._bangun(template, B._seed(1, template.id, HARI, 0, 1, 0), 1).soal
        lain = B._bangun(template, B._seed(1, template.id, HARI, 0, 1, 1), 1).soal
        if awal.teks != lain.teks:
            return template
    raise AssertionError("tidak ada jenis dengan percobaan berbeda")


def test_soal_belajar_tidak_pernah_sama_dengan_soal_tersimpan_anak(hidup):
    template = _template_dengan_percobaan_berbeda()
    sebelum = _soal(hidup, template)[0]
    assert html.escape(sebelum.soal.teks) in _minta(hidup, _alamat_soal(template, 0, 1)).teks
    _samakan(hidup, template, sebelum.soal)
    sesudah = _minta(hidup, _alamat_soal(template, 0, 1)).teks
    assert html.escape(sebelum.soal.teks) not in sesudah
    tampil = _soal(hidup, template)[0]
    assert C.tanda_tangan(tampil.soal) != C.tanda_tangan(sebelum.soal) and html.escape(tampil.soal.teks) in sesudah


def test_contoh_tidak_pernah_sama_dengan_soal_tersimpan_anak(hidup):
    template = _template_dengan_percobaan_berbeda()
    contoh = CC.contoh_soal(template.id, hidup.anak, HARI, frozenset())
    _samakan(hidup, template, contoh)
    halaman = _minta(hidup, f"{DASAR}/jenis?t={template.id}").teks
    with hidup.buka() as kon:
        tersimpan = CC.tanda_tersimpan(kon, hidup.anak, [template.id])
    baru = CC.contoh_soal(template.id, hidup.anak, HARI, tersimpan)
    assert C.tanda_tangan(baru) != C.tanda_tangan(contoh) and html.escape(baru.teks) in halaman


# ---------- guard d dan e ----------

def test_alur_lengkap_tidak_menambah_baris_sesi_atau_soal_lomba(hidup):
    sebelum = (_hitung(hidup, "lomba_sesi"), _hitung(hidup, "lomba_soal"), _hitung(hidup, "lomba_jawaban"))
    for template in (PG_T, ISIAN_T):
        _minta(hidup, DASAR)
        _minta(hidup, f"{DASAR}/jenis?t={template.id}")
        for nomor in range(1, 6):
            _minta(hidup, _alamat_soal(template, 0, nomor))
            _jawab(hidup, template, 0, nomor, _salah(_soal(hidup, template)[nomor - 1]))
        _minta(hidup, f"{DASAR}/selesai?t={template.id}&p=0")
    assert (_hitung(hidup, "lomba_sesi"), _hitung(hidup, "lomba_soal"), _hitung(hidup, "lomba_jawaban")) == sebelum
    assert _hitung(hidup, "lomba_belajar_selesai") == 2


def test_label_kesalahan_pengecoh_tidak_pernah_tampil_ke_anak(hidup):
    with_kesalahan = 0
    for template in (t for t in POOL if t.jenis == C.JENIS_PG):
        asli = [C.buat_soal(template, random.Random(B._seed(hidup.anak, template.id, HARI, 0, n, 0)))
                for n in range(1, 6)]
        butir = _soal(hidup, template)
        halaman = [_minta(hidup, _alamat_soal(template, 0, n)).teks for n in range(1, 6)]
        halaman += [_jawab(hidup, template, 0, n, _salah(butir[n - 1])).teks for n in range(1, 6)]
        halaman += [_minta(hidup, f"{DASAR}/jenis?t={template.id}").teks]
        gabungan = "\n".join(halaman)
        for soal in asli:
            for pengecoh in soal.pengecoh:
                with_kesalahan += 1
                assert html.escape(pengecoh.kesalahan) not in gabungan, (template.id, pengecoh.kesalahan)
    assert with_kesalahan > 0
