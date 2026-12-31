"""CSP untuk pemutar video "Tonton caranya": `frame-src` hanya bila markup tombol sungguhan ada (Tahap 2).

Tanpa penanda, header CSP BYTE-IDENTIK dengan sebelum fitur ini (baris dasar di bawah diambil dari kode sebelum perubahan).
Dengan penanda: `frame-src` tepat satu host, dan hash skrip pemutar. Teks yang sudah di-escape tidak memicu.
"""
import base64
import hashlib
import html
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_security  # noqa: E402
import lomba_video_pemutar as P  # noqa: E402
import orang_tua_bantu_ai as BA  # noqa: E402
import web  # noqa: E402

ID_A = "dQw4w9WgXcQ"
GAYA = "style-src 'unsafe-inline'; font-src 'self'; "
TUTUP = "form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
FRAME = "frame-src https://www.youtube-nocookie.com; "
HASH_OFFLINE = "'sha256-qTPKadPfi198I0JPpLcX9Oa+/zhXPyKh81yHHnR1P8Y='"
DASAR_TAUTAN_POLOS = ("default-src 'none'; img-src 'self' data:; manifest-src 'self'; " + GAYA
                      + "script-src 'none'; connect-src 'self'; " + TUTUP)
DASAR_TAUTAN_SKRIP = ("default-src 'none'; img-src 'self' data:; manifest-src 'self'; " + GAYA
                      + "script-src 'sha256-gaaMFNHZyRta8zB2VHkWLMP4tMxJ+d8v3dTW7nw2r6M='; connect-src 'self'; " + TUTUP)
GAYA_PRIVAT = GAYA + "manifest-src 'self'; "  # halaman privat non-guru boleh membaca manifes aplikasi
DASAR_PRIVAT = "default-src 'none'; img-src 'self'; " + GAYA_PRIVAT + "script-src " + HASH_OFFLINE + "; " + TUTUP
DASAR_ADMIN_POLOS = "default-src 'none'; img-src 'self'; " + GAYA + "script-src 'none'; " + TUTUP
DASAR_ADMIN_SANDI = ("default-src 'none'; img-src 'self'; " + GAYA + "connect-src 'self'; "
                     "script-src 'sha256-ungWv48Bz+pBQUDeXa4iI7ADYaOWF3qctBD/YfIAFa0='; " + TUTUP)


def _hash(teks: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(teks.encode()).digest()).decode("ascii") + "'"


class _Palsu:
    """Penangan palsu secukupnya untuk `Penangan._kirim_privat`: merekam header."""

    def __init__(self):
        self.header, self.headers, self.client_address, self.path = [], {}, ("127.0.0.1", 1), "/x"
        self.wfile = io.BytesIO()

    def send_response(self, kode): pass
    def send_header(self, nama, nilai): self.header.append((nama, nilai))
    def end_headers(self): pass
    def _principal(self): return None
    def _ambil_token(self): return None


def _csp_privat(isi: bytes) -> str:
    palsu = _Palsu()
    web.Penangan._kirim_privat(palsu, isi)
    return dict(palsu.header)["Content-Security-Policy"]


def _isi(tombol: str = "", skrip: str = "") -> bytes:
    return f"<html><body><p>halaman</p>{tombol}{skrip}</body></html>".encode()


# --- Baris dasar: tanpa penanda byte-identik -----------------------------------------------------

def test_csp_tautan_tanpa_penanda_identik_dengan_sebelumnya():
    assert web.csp_tautan(b"<html>polos</html>") == DASAR_TAUTAN_POLOS
    assert web.csp_tautan(b"<html><script>var a=1;</script></html>") == DASAR_TAUTAN_SKRIP


def test_kirim_privat_tanpa_penanda_identik_dengan_sebelumnya():
    assert _csp_privat(b"<html>polos</html>") == DASAR_PRIVAT
    assert _csp_privat(_isi()) == DASAR_PRIVAT


def test_header_privat_admin_tanpa_penanda_identik_dengan_sebelumnya():
    assert admin_security.header_privat()["Content-Security-Policy"] == DASAR_ADMIN_POLOS
    assert admin_security.header_privat(skrip_sandi="abc", connect_self=True)["Content-Security-Policy"] == DASAR_ADMIN_SANDI
    assert admin_security.header_privat(frame_video=False)["Content-Security-Policy"] == DASAR_ADMIN_POLOS


@pytest.mark.parametrize("beranda_guru", [False, True], ids=["non_guru", "guru"])
def test_kirim_privat_memuat_manifest_src_tepat_sekali(beranda_guru):
    palsu = _Palsu()
    web.Penangan._kirim_privat(palsu, _isi(), beranda_guru=beranda_guru)
    csp = dict(palsu.header)["Content-Security-Policy"]

    assert [b.strip() for b in csp.split(";") if b.strip().startswith("manifest-src")] == ["manifest-src 'self'"]


# --- Dengan penanda ------------------------------------------------------------------------------

def test_csp_tautan_dengan_penanda_menambah_frame_src_tepat_satu_host_dan_hash_skrip():
    isi = _isi(P.tombol(ID_A), P.SKRIP_VIDEO)

    csp = web.csp_tautan(isi)

    assert FRAME in csp and csp.count("frame-src") == 1
    assert csp.index("script-src") < csp.index("frame-src") < csp.index("connect-src")
    assert _hash(P.ISI_SKRIP_VIDEO) in csp
    assert csp.replace(FRAME, "").replace(_hash(P.ISI_SKRIP_VIDEO), "'none'") == DASAR_TAUTAN_POLOS.replace("'none'; connect", "'none'; connect")


def test_csp_tautan_frame_src_tanpa_wildcard_dan_tanpa_host_lain():
    csp = web.csp_tautan(_isi(P.tombol(ID_A), P.SKRIP_VIDEO))
    sumber = [bagian.split()[1:] for bagian in csp.split(";") if bagian.strip().startswith("frame-src")]

    assert sumber == [["https://www.youtube-nocookie.com"]]
    assert "youtube.com " not in csp and "*" not in csp and "default-src 'none'" in csp


def test_kirim_privat_dengan_penanda_menambah_frame_src_dan_hash_skrip():
    isi = _isi(P.tombol(ID_A), P.SKRIP_VIDEO)

    csp = _csp_privat(isi)

    assert FRAME in csp and csp.count("frame-src") == 1
    assert csp.index("script-src") < csp.index("frame-src") < csp.index("form-action")
    assert _hash(P.ISI_SKRIP_VIDEO) in csp and HASH_OFFLINE in csp


def test_kirim_privat_skrip_video_tanpa_markup_skrip_tidak_menambah_hash():
    csp = _csp_privat(_isi(P.tombol(ID_A)))

    assert FRAME in csp and _hash(P.ISI_SKRIP_VIDEO) not in csp


def test_kirim_privat_bersama_skrip_salin_ai_memuat_kedua_hash():
    csp = _csp_privat(_isi(P.tombol(ID_A), BA.SKRIP_BANTU_AI + P.SKRIP_VIDEO))

    assert _hash(P.ISI_SKRIP_VIDEO) in csp and _hash(BA.SKRIP_BANTU_AI[8:-9]) in csp


@pytest.mark.parametrize("fungsi", [web.csp_tautan, _csp_privat], ids=["tautan", "privat"])
def test_teks_yang_di_escape_mirip_penanda_tidak_memicu_frame_src(fungsi):
    tiruan = html.escape(P.tombol(ID_A))
    isi = _isi(f"<p>{tiruan}</p>")

    assert "frame-src" not in fungsi(isi)


def test_header_privat_admin_dengan_frame_video_menambah_frame_src_sebelum_form_action():
    csp = admin_security.header_privat(skrip_sandi="abc", frame_video=True)["Content-Security-Policy"]

    assert FRAME in csp and csp.count("frame-src") == 1
    assert csp.index("script-src") < csp.index("frame-src") < csp.index("form-action")
    assert csp.replace(FRAME, "") == admin_security.header_privat(skrip_sandi="abc")["Content-Security-Policy"]


def test_admin_kirim_privat_menyalakan_frame_src_hanya_untuk_markup_tombol():
    import admin_http

    def csp(isi: bytes) -> str:
        palsu = _Palsu()
        admin_http._kirim_privat(palsu, isi)
        return dict(palsu.header)["Content-Security-Policy"]

    assert "frame-src" not in csp(b"<html>polos</html>")
    assert "frame-src" not in csp(_isi(f"<p>{html.escape(P.tombol(ID_A))}</p>"))
    assert FRAME in csp(_isi(P.tombol(ID_A)))


# --- video sendiri: media-src, dan empat keadaan --------------------------------------------------

ID_S = "jgm.041.v01"
MEDIA = "media-src https://video.jagomat.id; "
KEADAAN = {
    "tanpa": ((), ""),
    "youtube": ((ID_A,), FRAME),
    "sendiri": ((ID_S,), MEDIA),
    "keduanya": ((ID_S, ID_A), FRAME + MEDIA),
}


def _isi_keadaan(ids) -> bytes:
    return _isi("".join(P.tombol(i) for i in ids), P.SKRIP_VIDEO if ids else "")


def _csp_admin(isi: bytes) -> str:
    import admin_http

    palsu = _Palsu()
    admin_http._kirim_privat(palsu, isi)
    return dict(palsu.header)["Content-Security-Policy"]


@pytest.mark.parametrize("keadaan", list(KEADAAN))
def test_csp_tautan_persis_per_keadaan(keadaan):
    ids, arahan = KEADAAN[keadaan]
    skrip = _hash(P.ISI_SKRIP_VIDEO) if ids else "'none'"

    assert web.csp_tautan(_isi_keadaan(ids)) == (
        "default-src 'none'; img-src 'self' data:; manifest-src 'self'; " + GAYA
        + "script-src " + skrip + "; " + arahan + "connect-src 'self'; " + TUTUP)


@pytest.mark.parametrize("keadaan", list(KEADAAN))
def test_kirim_privat_persis_per_keadaan(keadaan):
    ids, arahan = KEADAAN[keadaan]
    skrip = (_hash(P.ISI_SKRIP_VIDEO) + " " if ids else "") + HASH_OFFLINE

    assert _csp_privat(_isi_keadaan(ids)) == (
        "default-src 'none'; img-src 'self'; " + GAYA_PRIVAT + "script-src " + skrip + "; " + arahan + TUTUP)


@pytest.mark.parametrize("keadaan", list(KEADAAN))
def test_admin_kirim_privat_persis_per_keadaan(keadaan):
    ids, arahan = KEADAAN[keadaan]

    assert _csp_admin(_isi_keadaan(ids)) == (
        "default-src 'none'; img-src 'self'; " + GAYA + "script-src 'none'; " + arahan + TUTUP)


def test_header_privat_media_video_menambah_media_src_saja():
    dasar = admin_security.header_privat(skrip_sandi="abc")["Content-Security-Policy"]
    csp = admin_security.header_privat(skrip_sandi="abc", media_video=True)["Content-Security-Policy"]
    dua = admin_security.header_privat(skrip_sandi="abc", frame_video=True, media_video=True)["Content-Security-Policy"]

    assert MEDIA in csp and "frame-src" not in csp and csp.replace(MEDIA, "") == dasar
    assert FRAME + MEDIA in dua and dua.replace(FRAME + MEDIA, "") == dasar
    assert admin_security.header_privat(media_video=False)["Content-Security-Policy"] == DASAR_ADMIN_POLOS


@pytest.mark.parametrize("fungsi", [web.csp_tautan, _csp_privat, _csp_admin], ids=["tautan", "privat", "admin"])
def test_teks_mirip_penanda_video_sendiri_tidak_memicu_media_src(fungsi):
    csp = fungsi(_isi(f"<p>{html.escape(P.tombol(ID_S))} https://video.jagomat.id/041-v01.mp4</p>"))

    assert "media-src" not in csp and "frame-src" not in csp
