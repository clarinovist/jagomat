"""Peran `orang_tua` (F1, Rilis A "pembaca"): dikenal, tetapi tidak membuka apa pun.

Plan `docs/plan/2026-12-24-akun-orang-tua.md`. Image ini harus membaca berkas akun dan sesi yang memuat peran baru
(supaya bisa jadi recovery Rilis B), menolaknya di semua permukaan guru, admin, dan murid, dan tidak menyediakan
jalur HTTP untuk membuat akunnya. Data seluruhnya sintetis.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_contracts  # noqa: E402
import admin_store  # noqa: E402
import auth  # noqa: E402
import auth_http  # noqa: E402
import database  # noqa: E402
import sessions  # noqa: E402
import students  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji  # noqa: E402

ORTU = "ortu_0123456789abcdef"
SANDI_ORTU = "sandi-ortu-sintetis-123"
ADMIN = "pengelola-sintetis"
SANDI_ADMIN = "sandi-pengelola-sintetis-123"
NAMA_ANAK = "Anak Sintetis O1"
ID_ORTU = "akun_" + "ab" * 16


# ── alat bantu ──────────────────────────────────────────────────────────────


@pytest.fixture()
def berkas(tmp_path, monkeypatch):
    """Berkas akun dan sesi sementara dengan keempat peran."""
    akun = tmp_path / "sandi.json"
    monkeypatch.setattr(auth, "BERKAS_SANDI", akun)
    monkeypatch.setattr(sessions, "BERKAS_SESI", tmp_path / "sesi.json")
    auth.tambah_akun(ADMIN, SANDI_ADMIN, "admin")
    auth.tambah_akun("guru-sintetis", SANDI_GURU, "guru")
    auth.tambah_akun("murid-sintetis", SANDI_MURID, "murid")
    auth.tambah_akun(ORTU, SANDI_ORTU, "orang_tua")
    return akun


@pytest.fixture()
def server(tmp_path, monkeypatch):
    uji = ServerUji(tmp_path, monkeypatch)
    try:
        with uji.buka() as kon:
            uji.anak = database.tambah_siswa(kon, NAMA_ANAK, "P3", pemilik="guru")
            uji.sesi = database.buat_sesi(kon, uji.anak, 7)
        auth.tambah_akun(ADMIN, SANDI_ADMIN, "admin")
        auth.tambah_akun(ORTU, SANDI_ORTU, "orang_tua")
        yield uji
    finally:
        uji.berhenti()


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _minta(uji, jalur, *, kuki=None, data=None) -> tuple[int, str, str]:
    """Permintaan tanpa mengikuti pengalihan -> (kode, Location, isi)."""
    isi = None if data is None else urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(uji.alamat + jalur, data=isi)
    if isi is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    if kuki:
        req.add_header("Cookie", "osn_sesi=" + kuki)
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return r.status, r.headers.get("Location") or "", r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location") or "", e.read().decode("utf-8", "replace")


def _kuki(nama, sandi) -> str:
    token = sessions.buat_dari_principal(auth.autentikasi(nama, sandi))
    assert token
    return token


def _masuk(uji, nama, sandi, **tambahan) -> tuple[int, str, str]:
    return _minta(uji, "/masuk", data={"nama": nama, "sandi": sandi, **tambahan})


# ── peran dan berkas akun ───────────────────────────────────────────────────


def test_orang_tua_dikenal_di_akhir_daftar_peran():
    assert auth.PERAN == ("admin", "guru", "murid", "orang_tua")


def test_berkas_akun_campuran_terbaca_dan_admin_tetap_bisa_masuk(berkas):
    assert auth.muat_sandi() is not None
    assert auth.autentikasi(ADMIN, SANDI_ADMIN).peran == "admin"
    assert auth.autentikasi(ORTU, SANDI_ORTU).peran == "orang_tua"


def test_peran_asing_tetap_menolak_seluruh_berkas(berkas):
    data = json.loads(berkas.read_text())
    akun = [dict(a, peran="wali_asing") if a["pengguna"] == ORTU else a for a in data["akun"]]
    berkas.write_text(json.dumps({**data, "akun": akun}))

    assert auth.muat_sandi() is None
    assert auth.autentikasi(ADMIN, SANDI_ADMIN) is None


def test_akun_orang_tua_tidak_boleh_punya_siswa_id(berkas):
    sebelum = berkas.read_bytes()

    with pytest.raises(ValueError):
        auth.tambah_akun("ortu_lain", SANDI_ORTU, "orang_tua", siswa_id=1)

    assert berkas.read_bytes() == sebelum


def test_alat_admin_tidak_punya_target_orang_tua():
    assert "orang_tua" not in admin_contracts.PERAN_TARGET


# ── siswa_dari_akun ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("peran", ["orang_tua", "guru", "admin"])
def test_siswa_dari_akun_menolak_peran_lain_walau_nama_sama(tmp_path, monkeypatch, peran):
    monkeypatch.setattr(auth, "BERKAS_SANDI", tmp_path / "sandi.json")
    db = tmp_path / "uji.db"
    database.siapkan(db)
    auth.tambah_akun("Kembar", SANDI_ORTU, peran)
    with database.buka(db) as kon:
        database.tambah_siswa(kon, "Kembar", pemilik="guru-sintetis")
        assert students.siswa_dari_akun(kon, "Kembar") is None


def test_siswa_dari_akun_tanpa_akun_tidak_memilih_siswa(tmp_path, monkeypatch):
    monkeypatch.setattr(auth, "BERKAS_SANDI", tmp_path / "sandi.json")
    db = tmp_path / "uji.db"
    database.siapkan(db)
    with database.buka(db) as kon:
        database.tambah_siswa(kon, "Tanpa Akun")
        assert students.siswa_dari_akun(kon, "Tanpa Akun") is None


# ── sesi: mode anak ─────────────────────────────────────────────────────────


def _principal_murid():
    return auth.autentikasi("murid-sintetis", SANDI_MURID)


def test_sesi_tanpa_mode_anak_tetap_sah_dan_tidak_menyimpan_field(berkas):
    token = sessions.buat_dari_principal(_principal_murid())

    assert "mode_anak_oleh" not in sessions.muat()[token]
    assert sessions.ambil_principal(token).peran == "murid"
    assert sessions.asal_mode_anak(token) is None


def test_sesi_mode_anak_mencatat_orang_tua_asal(berkas):
    token = sessions.buat_dari_principal(_principal_murid(), mode_anak_oleh=ID_ORTU)

    assert sessions.muat()[token]["mode_anak_oleh"] == ID_ORTU
    assert sessions.ambil_principal(token).peran == "murid"
    assert sessions.asal_mode_anak(token) == ID_ORTU


def test_buat_menerima_mode_anak_untuk_murid(berkas):
    akun = _principal_murid()

    token = sessions.buat(akun.pengguna, "murid", id_akun=akun.id_akun, revisi_auth=akun.revisi_auth,
                          mode_anak_oleh=ID_ORTU)

    assert sessions.asal_mode_anak(token) == ID_ORTU


@pytest.mark.parametrize("nama,sandi", [
    ("guru-sintetis", SANDI_GURU), (ADMIN, SANDI_ADMIN), (ORTU, SANDI_ORTU),
])
def test_mode_anak_ditolak_pada_peran_bukan_murid(berkas, nama, sandi):
    with pytest.raises(ValueError):
        sessions.buat_dari_principal(auth.autentikasi(nama, sandi), mode_anak_oleh=ID_ORTU)

    assert sessions.muat() == {}


def test_mode_anak_menolak_id_akun_tidak_sah(berkas):
    with pytest.raises(ValueError):
        sessions.buat_dari_principal(_principal_murid(), mode_anak_oleh="ortu")


def _tulis_entri_sesi(token: str, **ubah) -> None:
    data = sessions.muat()
    sessions.BERKAS_SESI.write_text(json.dumps({**data, token: {**data[token], **ubah}}))


def test_berkas_sesi_dengan_mode_anak_pada_bukan_murid_tidak_sah(berkas):
    token = sessions.buat_dari_principal(auth.autentikasi("guru-sintetis", SANDI_GURU))
    _tulis_entri_sesi(token, mode_anak_oleh=ID_ORTU)

    assert sessions.muat() == {}
    assert sessions.ambil_principal(token) is None
    with pytest.raises(ValueError):
        sessions.buat_dari_principal(_principal_murid())


@pytest.mark.parametrize("nilai", [None, "", "ortu", 7, "akun_" + "XY" * 16])
def test_berkas_sesi_dengan_mode_anak_cacat_tidak_sah(berkas, nilai):
    token = sessions.buat_dari_principal(_principal_murid())
    _tulis_entri_sesi(token, mode_anak_oleh=nilai)

    assert sessions.muat() == {}


def test_asal_mode_anak_hilang_setelah_revisi_akun_naik(berkas):
    akun = _principal_murid()
    token = sessions.buat_dari_principal(akun, mode_anak_oleh=ID_ORTU)

    auth.naikkan_revisi_auth(akun.id_akun)

    assert sessions.asal_mode_anak(token) is None


def test_asal_mode_anak_none_untuk_token_kosong_asing_atau_kedaluwarsa(berkas):
    token = sessions.buat_dari_principal(_principal_murid(), mode_anak_oleh=ID_ORTU, sekarang=0)

    assert sessions.asal_mode_anak(None) is None
    assert sessions.asal_mode_anak("tidak-ada") is None
    assert sessions.asal_mode_anak(token) is None


# ── pengalihan per peran ────────────────────────────────────────────────────


@pytest.mark.parametrize("nama,sandi,tujuan", [
    (ADMIN, SANDI_ADMIN, "/admin"),
    ("guru", SANDI_GURU, "/guru"),
    ("feby", SANDI_MURID, "/murid"),
    (ORTU, SANDI_ORTU, "/orang-tua"),
])
def test_login_dialihkan_menurut_peran(server, nama, sandi, tujuan):
    kode, lokasi, _ = _masuk(server, nama, sandi)

    assert (kode, lokasi) == (303, tujuan)


def test_orang_tua_tidak_mengikuti_tujuan_lanjut_dan_beranda_terbuka(server, monkeypatch):
    monkeypatch.setattr(auth_http.funnel_flag, "funnel_aktif", lambda: True)

    kode, lokasi, _ = _masuk(server, ORTU, SANDI_ORTU, lanjut=auth_http.RUTE_LANJUT_MULAI)

    assert (kode, lokasi) == (303, "/orang-tua")
    assert _minta(server, "/", kuki=_kuki(ORTU, SANDI_ORTU))[0] == 200


def test_peran_tanpa_pemetaan_tidak_jatuh_ke_guru(server, monkeypatch):
    """Peran yang sudah dikenal berkas akun tetapi belum punya beranda diarahkan ke "/", bukan ruang guru."""
    monkeypatch.setattr(auth, "PERAN", auth.PERAN + ("peran_baru",))
    auth.tambah_akun("akun-peran-baru", SANDI_ORTU, "peran_baru")

    kode, lokasi, _ = _masuk(server, "akun-peran-baru", SANDI_ORTU)

    assert (kode, lokasi) == (303, "/")


def test_beranda_peran_tak_dikenal_ke_landing():
    assert auth_http.beranda_peran("orang_tua") == "/orang-tua"
    assert auth_http.beranda_peran(None) == "/"
    assert auth_http.beranda_peran("asing") == "/"


# ── penolakan di permukaan guru, admin, murid ───────────────────────────────

# (jalur, peran pembanding yang juga tidak berhak di sana)
_GET_TERTUTUP = (
    ("/guru", "murid"), ("/ortu", "murid"), ("/guru/jadwal", "murid"), ("/guru/anak/{anak}", "murid"),
    ("/anak/{anak}", "murid"), ("/akun", "murid"), ("/akun/kontak", "murid"), ("/lembaga", "murid"),
    ("/sesi/{sesi}", "murid"), ("/sesi/{sesi}/lampiran", "murid"), ("/lampiran/1", "murid"),
    ("/lembar/{sesi}", "murid"), ("/laporan/{anak}", "murid"), ("/pesanan", "murid"),
    ("/cek-kemampuan/hasil", "murid"), ("/admin", "murid"), ("/admin/pesanan", "murid"),
    ("/murid", "guru"), ("/murid/sesi/{sesi}", "guru"), ("/murid/orang-tua", "guru"),
    ("/murid/orang-tua/peta", "guru"), ("/murid/pesanan", "guru"), ("/murid/paket", "guru"),
    ("/murid/latihan-harian", "guru"), ("/murid/langganan", "guru"), ("/pembayaran?produk=peta", "guru"),
)

_POST_TERTUTUP = (
    ("/akun", "murid", {"aksi": "sandi", "lama": SANDI_ORTU, "baru": "sandi-baru-sintetis-123",
                        "ulang": "sandi-baru-sintetis-123"}),
    ("/akun", "murid", {"aksi": "anak_baru", "nama": "Anak Susupan", "tingkat": "P3"}),
    ("/sesi/{sesi}", "murid", {"jawaban_1": "1"}),
    ("/sesi/{sesi}/bagikan", "murid", {}),
    ("/sesi/{sesi}/batalkan", "murid", {"alasan": "sintetis"}),
    ("/sesi/{sesi}/hapus", "murid", {}),
    ("/pesanan/buat", "murid", {}),
    ("/admin/sakelar", "murid", {}),
    ("/murid/sesi/{sesi}", "anonim", {"jawaban_1": "1"}),
    ("/murid/orang-tua/pin", "anonim", {"pin": "1234"}),
    ("/murid/latihan-harian/mulai", "anonim", {"tingkat": "P3"}),
    ("/murid/pesanan/pesan", "anonim", {}),
)

_PEMBANDING = {"murid": ("feby", SANDI_MURID), "guru": ("guru", SANDI_GURU), "anonim": None}


def _kuki_pembanding(peran: str):
    """Kuki peran pembanding; anonim (dipakai POST /murid: guru di sana jatuh ke 404 rute tak dikenal) tanpa kuki."""
    kredensial = _PEMBANDING[peran]
    return None if kredensial is None else _kuki(*kredensial)


def _cuplikan(server) -> tuple:
    """Seluruh state yang bisa ditulis rute: DB belajar, DB admin, berkas akun, berkas sesi."""
    with server.buka() as kon:
        belajar = tuple(kon.iterdump())
    with admin_store.buka_baca() as kon:
        admin = tuple(kon.iterdump())
    return belajar, admin, auth.BERKAS_SANDI.read_bytes(), sessions.BERKAS_SESI.read_bytes()


@pytest.mark.parametrize("jalur,pembanding", _GET_TERTUTUP, ids=[j for j, _ in _GET_TERTUTUP])
def test_get_orang_tua_ditolak_sama_seperti_peran_tak_berhak(server, jalur, pembanding):
    jalur = jalur.format(anak=server.anak, sesi=server.sesi)

    hasil = _minta(server, jalur, kuki=_kuki(ORTU, SANDI_ORTU))

    assert hasil[0] in (303, 401, 404)
    assert hasil == _minta(server, jalur, kuki=_kuki_pembanding(pembanding))


@pytest.mark.parametrize("jalur,pembanding,data", _POST_TERTUTUP,
                         ids=["%d:%s" % (i, k[0]) for i, k in enumerate(_POST_TERTUTUP)])
def test_post_orang_tua_ditolak_tanpa_efek(server, jalur, pembanding, data):
    jalur = jalur.format(sesi=server.sesi)
    kuki_ortu = _kuki(ORTU, SANDI_ORTU)
    kuki_lain = _kuki_pembanding(pembanding)
    sebelum = _cuplikan(server)

    hasil = _minta(server, jalur, kuki=kuki_ortu, data=data)

    assert hasil[0] in (303, 401, 404)
    assert _cuplikan(server) == sebelum
    assert hasil == _minta(server, jalur, kuki=kuki_lain, data=data)


# ── panel admin tetap hidup ─────────────────────────────────────────────────


@pytest.mark.parametrize("jalur", ["/admin", "/admin?section=siswa", "/admin?section=siswa&filter=akun_lama"])
def test_panel_admin_tetap_terbuka_saat_ada_akun_orang_tua(server, jalur):
    kode, _, isi = _minta(server, jalur, kuki=_kuki(ADMIN, SANDI_ADMIN))

    assert kode == 200
    assert ORTU not in isi
