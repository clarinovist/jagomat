"""Pembantu tes alat admin akun orang tua (F5b): HTTP tanpa ikut pengalihan dan isian form halaman. Data sintetis."""
import html
import re
import urllib.error
import urllib.parse
import urllib.request

import auth
import database
import kontak_akun
import sessions
from akun_ortu_kit import WA, WA_LAIN
from http_test_kit import _basic

SANDI_ADMIN = "sandi-admin-sintetis"
WA_BARU = "6281200000009"
ALASAN = "pemohon sudah dipastikan"
RUTE = "/admin/siswa/ortu/"
POLA_FORM = re.compile(r'<form method="post" action="(/admin/siswa/ortu/[a-z]+)"[^>]*>(.*?)</form>', re.S)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="([a-z_]+)" value="([^"]*)">')


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def minta(server, jalur, *, token=None, basic=None, data=None, header=None):
    """(kode, isi, header) tanpa mengikuti pengalihan."""
    isi = None if data is None else urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(server.alamat + jalur, data=isi, method="GET" if isi is None else "POST")
    if isi is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    if token:
        req.add_header("Cookie", "osn_sesi=" + token)
    if basic:
        req.add_header("Authorization", _basic(*basic))
    for nama, nilai in (header or {}).items():
        req.add_header(nama, nilai)
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8"), dict(r.headers)
    except urllib.error.HTTPError as galat:
        return galat.code, galat.read().decode("utf-8", "replace"), dict(galat.headers)


def keadaan(server) -> tuple:
    """Potret akun, sesi, dan DB belajar untuk memastikan tidak ada efek samping."""
    with server.buka() as kon:
        dump = tuple(kon.iterdump())
    sesi = sessions.BERKAS_SESI.read_bytes() if sessions.BERKAS_SESI.exists() else b""
    return auth.BERKAS_SANDI.read_bytes(), sesi, dump


def token_dari(pengguna, sandi) -> str:
    return sessions.buat_dari_principal(auth.autentikasi(pengguna, sandi))


def id_admin() -> str:
    return auth.cari_akun("admin-sintetis")["id_akun"]


def alamat(siswa_id) -> str:
    return "/admin?section=siswa&id=%d&tab=orang_tua" % siswa_id


def halaman(server, token, siswa_id) -> str:
    kode, isi, _ = minta(server, alamat(siswa_id), token=token)
    assert kode == 200, kode
    return isi


def isian(isi: str, rute: str) -> dict:
    """Field tersembunyi form aksi `rute` pada halaman."""
    cocok = [badan for aksi, badan in POLA_FORM.findall(isi) if aksi == RUTE + rute]
    assert len(cocok) == 1, "form %s tidak ada tepat satu" % rute
    return {nama: html.unescape(nilai) for nama, nilai in POLA_HIDDEN.findall(cocok[0])}


def kirim(server, token, rute, data, header=None):
    return minta(server, RUTE + rute, token=token, data=data, header=header)


def aksi(server, admin, siswa_id, rute, **tambahan):
    data = {**isian(halaman(server, admin, siswa_id), rute), "reauth": SANDI_ADMIN, "alasan": ALASAN, **tambahan}
    return kirim(server, admin, rute, data)


def tinjau(server, admin, siswa_id, wa=WA_LAIN, alasan=ALASAN):
    data = {**isian(halaman(server, admin, siswa_id), "tinjau"), "wa": wa, "alasan": alasan}
    return kirim(server, admin, "tinjau", data)


def sambung(server, admin, siswa_id, wa=WA_LAIN):
    kode, isi, _ = tinjau(server, admin, siswa_id, wa)
    assert kode == 200, (kode, isi[-600:])
    data = {**isian(isi, "sambung"), "reauth": SANDI_ADMIN}
    return kirim(server, admin, "sambung", data)


def baris(server, sql, argumen=()):
    with server.buka() as kon:
        return [tuple(b) for b in kon.execute(sql, argumen)]


def jejak(server):
    return baris(server, "SELECT id_akun, aksi, oleh, alasan FROM ortu_jejak ORDER BY id")


def masuk(server, nama, sandi):
    kode, _, tajuk = minta(server, "/masuk", data={"nama": nama, "sandi": sandi})
    return kode, tajuk.get("Location")


def tanpa_nomor(teks: str) -> None:
    for nomor in (WA, WA_LAIN, WA_BARU):
        assert nomor not in teks and nomor[2:] not in teks, "nomor penuh bocor"


def kontak_anak(server, pengguna_siswa_id) -> str:
    akun = next(a for a in auth.muat_akun() if a.get("siswa_id") == pengguna_siswa_id)
    with server.buka() as kon:
        kontak = kontak_akun.ambil(kon, akun["id_akun"])
    return None if kontak is None else kontak["wa"]


def potret_anak(server) -> tuple:
    murid = sorted((a["pengguna"], str(a.get("siswa_id"))) for a in auth.muat_akun() if a.get("peran") == "murid")
    return (murid, baris(server, "SELECT * FROM siswa ORDER BY id"),
            baris(server, "SELECT * FROM kontak_akun ORDER BY id_akun"))


def semua_isian(server, admin, keluarga, anak_lama) -> dict:
    """Isian sah milik admin untuk keenam rute (dipakai ulang oleh peran lain)."""
    tersambung = halaman(server, admin, keluarga.siswa_id)
    _, tinjauan, _ = tinjau(server, admin, anak_lama)
    dasar = {"reauth": SANDI_ADMIN, "alasan": ALASAN}
    return {
        "tinjau": {**isian(halaman(server, admin, anak_lama), "tinjau"), "wa": WA_LAIN, "alasan": ALASAN},
        "sambung": {**isian(tinjauan, "sambung"), "reauth": SANDI_ADMIN},
        "lepas": {**isian(tersambung, "lepas"), **dasar},
        "sandi": {**isian(tersambung, "sandi"), **dasar},
        "nomor": {**isian(tersambung, "nomor"), **dasar, "wa": WA_BARU},
        "hapus": {**isian(tersambung, "hapus"), **dasar},
    }
