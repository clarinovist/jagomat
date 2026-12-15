"""Jaring pengaman rute — exception tak terduga jangan jadi 502 kosong.

Insiden 3 Sep 2026: pembuat sesi remedial (fitur sudah dicabut) melempar KeyError di dalam
do_POST. BaseHTTPRequestHandler tidak menulis apa pun ke socket saat
handler melempar, koneksi diputus, dan Caddy di depannya menerjemahkan itu
menjadi **502 Bad Gateway** — halaman kosong tanpa penjelasan, tanpa jejak
di UI, dan tanpa cara pengguna tahu harus berbuat apa.

Kontrak yang dikunci di sini:

  1. Exception di handler menghasilkan respons HTTP 500 yang UTUH, bukan
     koneksi putus. Beda 500 vs 502 bukan kosmetik: 500 berarti aplikasi
     hidup dan menjawab, 502 berarti aplikasi mati dari sudut pandang
     reverse proxy — dua investigasi yang sangat berbeda.
  2. Halamannya berbahasa manusia, tanpa traceback. Detail teknis tetap
     tercetak ke log server (satu-satunya tempat yang aman untuk itu).
  3. Rute yang sudah menjawab (sudah mengirim header) tidak boleh ditimpa
     respons kedua — itu merusak respons yang sebenarnya valid.
"""

from __future__ import annotations

import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import database  # noqa: E402
import guru_diagnosis_baca  # noqa: E402
import session_http  # noqa: E402
import web  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji  # noqa: E402


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    yield s
    s.berhenti()


def _bikin_meledak(monkeypatch, modul, nama_fungsi):
    """Paksa satu fungsi yang dipanggil handler melempar exception."""

    def peledak(*a, **k):
        raise KeyError("template_hantu")

    monkeypatch.setattr(modul, nama_fungsi, peledak)


def test_post_yang_meledak_menjawab_500_bukan_koneksi_putus(server, monkeypatch):
    """Inilah bentuk persis insiden 502: KeyError di dalam do_POST."""
    with server.buka() as kon:
        sid = database.tambah_siswa(kon, "AnakLedak", pemilik="guru")
    _bikin_meledak(monkeypatch, session_http, "tangani_pembuatan_biasa")

    kode, isi, _ = server.minta(
        f"/sesi-baru/{sid}", auth=("guru", SANDI_GURU), data={}
    )
    assert kode == 500, (
        "handler yang meledak memutus koneksi (Caddy -> 502); "
        "seharusnya menjawab 500 utuh"
    )
    assert isi, "respons 500 kosong — pengguna tidak diberi tahu apa pun"


def test_halaman_500_tidak_membocorkan_traceback(server, monkeypatch):
    """Detail teknis milik log, bukan milik layar pengguna."""
    with server.buka() as kon:
        sid = database.tambah_siswa(kon, "AnakLedak2", pemilik="guru")
    _bikin_meledak(monkeypatch, session_http, "tangani_pembuatan_biasa")

    _, isi, _ = server.minta(
        f"/sesi-baru/{sid}", auth=("guru", SANDI_GURU), data={}
    )
    # Catatan: jangan meng-assert substring terlalu umum seperti "line " —
    # layout halaman memuat JS toggle mata sandi yang mengandung kata itu
    # ("inline"), jadi assertion-nya false positive, bukan kebocoran.
    for bocor in ("Traceback", "KeyError", "template_hantu",
                  "web.py", "database.py", "File \""):
        assert bocor not in isi, f"halaman galat membocorkan {bocor!r}"


def test_halaman_500_menjelaskan_dalam_bahasa_manusia(server, monkeypatch):
    with server.buka() as kon:
        sid = database.tambah_siswa(kon, "AnakLedak3", pemilik="guru")
    _bikin_meledak(monkeypatch, session_http, "tangani_pembuatan_biasa")

    _, isi, _ = server.minta(
        f"/sesi-baru/{sid}", auth=("guru", SANDI_GURU), data={}
    )
    assert "Ada yang bermasalah" in isi
    assert isi.count("/aset/maskot-bingung-v4-96.png") == 1
    assert "coba lagi" in isi.lower()


def test_get_yang_meledak_juga_500(server, monkeypatch):
    """Bukan cuma POST — GET berdata punya lubang yang sama."""
    with server.buka() as kon:
        sid = database.tambah_siswa(kon, "AnakLedak4", pemilik="guru")

    def peledak(*a, **k):
        raise RuntimeError("gagal baca")

    monkeypatch.setattr(guru_diagnosis_baca, "data_tab", peledak)

    kode, _, _ = server.minta(
        f"/anak/{sid}?section=latihan", auth=("guru", SANDI_GURU)
    )
    assert kode == 500, "GET yang meledak memutus koneksi, bukan menjawab 500"


def test_respons_normal_tidak_terpengaruh_jaring_pengaman(server):
    """Jaring pengaman tidak boleh mengubah jalur yang sehat."""
    with server.buka() as kon:
        sid = database.tambah_siswa(kon, "AnakSehat", pemilik="guru")
    kode, isi, _ = server.minta(f"/anak/{sid}", auth=("guru", SANDI_GURU))
    assert kode == 200
    assert "AnakSehat" in isi


def test_galat_setelah_header_terkirim_tidak_ditimpa(server, monkeypatch):
    """Rute yang sudah menjawab tidak boleh dapat respons status KEDUA.

    Dua status line dalam satu koneksi merusak respons yang valid (dan
    membingungkan keep-alive di sisi Caddy). Penanganan galat harus
    menyerah kalau header sudah keluar.

    Assertion-nya menghitung status line yang benar-benar ditulis ke
    socket, BUKAN kode yang diterima klien: mutation test membuktikan
    versi yang hanya meng-assert `kode == 200` tetap lolos walau penjaganya
    dilepas — klien membaca respons pertama saja dan tidak pernah melihat
    respons kedua yang tertinggal di socket.

    Penting: respons kedua ditulis di THREAD server, setelah klien sudah
    menerima yang pertama. Tanpa menunggu handler benar-benar selesai,
    assertion balapan dengan thread itu dan mutasi lolos — ini pun
    ketahuan lewat mutation test, bukan lewat membaca kode.
    """
    import threading

    tercatat = []
    selesai = threading.Event()
    asli_status = web.Penangan.send_response

    def catat(self, kode, *a, **k):
        tercatat.append(kode)
        return asli_status(self, kode, *a, **k)

    def rute_kirim_lalu_meledak(self):
        self._kirim(b"<html>sudah dijawab</html>", 200)
        raise RuntimeError("meledak SESUDAH respons terkirim")

    def do_get_bertanda(self):
        try:
            asli_do_get(self)
        finally:
            selesai.set()

    asli_do_get = web.Penangan.do_GET
    monkeypatch.setattr(web.Penangan, "send_response", catat)
    monkeypatch.setattr(web.Penangan, "_rute_get", rute_kirim_lalu_meledak)
    monkeypatch.setattr(web.Penangan, "do_GET", do_get_bertanda)

    kode, isi, _ = server.minta("/apa-saja")
    assert kode == 200
    assert selesai.wait(5), "handler tidak selesai"
    assert tercatat == [200], (
        f"respons status ditulis lebih dari sekali: {tercatat} — "
        "penanganan galat menimpa respons yang sudah valid"
    )


SANDI_ADMIN_UJI = "sandi-admin-galat-uji-123"


def _gagal_di_rute_get(monkeypatch):
    """Paksa dispatch GET melempar, supaya jalur 500 (`_galat_500`) yang dipakai."""

    def gagal(self):
        raise RuntimeError("galat-sintetis-500")

    monkeypatch.setattr(web.Penangan, "_rute_get", gagal)


def _tanpa_jejak_teknis(isi):
    for bocor in ("Traceback", "RuntimeError", "galat-sintetis-500", 'File "'):
        assert bocor not in isi, f"halaman galat membocorkan {bocor!r}"


def _post_mentah(server, tubuh: bytes, jalur: str = "/masuk"):
    """POST tubuh biner apa adanya; kembali (kode, isi) baik respons sukses maupun galat."""
    req = urllib.request.Request(
        server.alamat + jalur, data=tubuh, method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


@pytest.mark.parametrize(
    "auth_uji, jalur, beranda",
    [
        (None, "/apa-saja", "/"),
        (("guru", SANDI_GURU), "/guru", "/guru"),
        (("feby", SANDI_MURID), "/murid", "/murid"),
        (("pengelola", SANDI_ADMIN_UJI), "/admin", "/admin"),
    ],
)
def test_500_menawarkan_coba_lagi_dan_beranda_sesuai_peran(server, monkeypatch, auth_uji, jalur, beranda):
    auth.tambah_akun("pengelola", SANDI_ADMIN_UJI, "admin", path=auth.BERKAS_SANDI)
    _gagal_di_rute_get(monkeypatch)

    kode, isi, _ = server.minta(jalur, auth=auth_uji)

    assert kode == 500
    assert '<a href="">Coba lagi</a>' in isi
    assert f'<a class="pesan-aksi-kedua-st" href="{beranda}">Kembali ke beranda</a>' in isi
    assert isi.count('class="pesan-aksi-kedua-st"') == 1
    _tanpa_jejak_teknis(isi)


def test_500_tetap_terkirim_walau_peran_gagal_dibaca(server, monkeypatch):
    """Jalur galat tidak boleh ikut melempar: peran yang gagal dibaca jatuh ke beranda publik."""
    _gagal_di_rute_get(monkeypatch)

    def identitas_rusak(self):
        raise RuntimeError("identitas-rusak-sintetis")

    monkeypatch.setattr(web.Penangan, "_peran_saya", identitas_rusak)
    kode, isi, _ = server.minta("/guru", auth=("guru", SANDI_GURU))

    assert kode == 500
    assert '<a class="pesan-aksi-kedua-st" href="/">Kembali ke beranda</a>' in isi
    assert "identitas-rusak-sintetis" not in isi
    _tanpa_jejak_teknis(isi)


def test_413_di_masuk_menjelaskan_batas_tanpa_menggemakan_isian(server):
    sentinel = "SENTINEL-BESAR-SINTETIS"
    tubuh = ("pengguna=" + sentinel + "&sandi=" + "x" * 9000).encode()

    kode, isi = _post_mentah(server, tubuh)

    assert kode == 413
    assert "<h1>Isian terlalu besar</h1>" in isi
    assert "Kecilkan berkasnya atau persingkat isinya, lalu kirim lagi." in isi
    assert '<a class="pesan-aksi-kedua-st" href="/">Kembali ke beranda</a>' in isi
    assert "Kembali ke form" not in isi
    assert sentinel not in isi


def test_400_di_masuk_menjelaskan_form_tanpa_menggemakan_isian(server):
    sentinel = "SENTINEL-KECIL-SINTETIS"
    tubuh = b"pengguna=" + sentinel.encode() + b"&sandi=\xff\xfe"

    kode, isi = _post_mentah(server, tubuh)

    assert kode == 400
    assert "<h1>Form tidak bisa dikirim</h1>" in isi
    assert "Muat ulang halaman form, lalu kirim lagi." in isi
    assert '<a class="pesan-aksi-kedua-st" href="/">Kembali ke beranda</a>' in isi
    assert sentinel not in isi
