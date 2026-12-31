"""Rute lupa sandi: jawaban yang tidak membedakan, GET tanpa efek, isian ketat, dan batas tebakan."""
import logging
import threading
from types import SimpleNamespace

import pytest

import auth
import laju_masuk
import surel_ortu_alamat as alamat
import surel_ortu_http as http
import surel_ortu_kirim as kirim
import surel_ortu_sandi as sandi
import surel_ortu_sandi_http as sandi_http
from surel_ortu_kit import (AKUN_A, AKUN_B, SANDI_BARU, SANDI_LAMA, SUREL_A, SUREL_B, WA_A, WA_B,  # noqa: F401
                            Penangan, aktifkan, baca_semua, daftar_alamat, daftarkan_ortu, isolasi_surel, keadaan_db,
                            lingkungan, waktu)

RUTE_MINTA = "/surel/lupa-sandi"
ISI_TERKIRIM = ("Kalau nomor itu punya akun dan emailnya sudah dikonfirmasi, tautan untuk membuat sandi baru sedang "
                "dikirim. Tautannya berlaku 1 jam.")


@pytest.fixture(autouse=True)
def jam_laju_dan_latar(monkeypatch):
    """Jam dipaku, hitungan laju dikosongkan, dan pengiriman latar hanya dihitung (tidak pernah jalan)."""
    jam = SimpleNamespace(kini=waktu(), latar=[])
    monkeypatch.setattr(sandi_http, "_kini", lambda: jam.kini)
    monkeypatch.setattr(kirim, "jalankan_latar", lambda: jam.latar.append(1))
    laju_masuk._reset()
    yield jam
    laju_masuk._reset()


@pytest.fixture
def keluarga(lingkungan):
    daftarkan_ortu()
    aktifkan(kini=waktu(hari=-1))
    return lingkungan


def get(jalur, **opsi):
    p = Penangan(**opsi)
    assert http.tangani_get(p, jalur) is True
    return p


def post(jalur, form=None, **opsi):
    p = Penangan(None, {} if form is None else form, **opsi)
    assert http.tangani_post(p, jalur) is True
    return p


def minta(wa=WA_A, **opsi):
    return post(RUTE_MINTA, {"wa": wa}, **opsi)


def _token(kini=None) -> str:
    assert sandi.minta(WA_A, kini or waktu()) is True
    import json
    return json.loads(baca_semua("SELECT data FROM kiriman WHERE jenis = 'sandi' AND status = 'antre'")[0][0])["token"]


def _jalur(token: str) -> str:
    return "/surel/sandi/" + token


def ganti(token, baru=SANDI_BARU, ulang=None, **opsi):
    return post(_jalur(token), {"sandi_baru": baru, "sandi_ulang": baru if ulang is None else ulang}, **opsi)


def _masuk(kata):
    return auth.autentikasi(auth.nama_akun_orang_tua(AKUN_A), kata)


# ── Permintaan ──────────────────────────────────────────────────────────


def test_minta_dijawab_halaman_cek_email(keluarga, jam_laju_dan_latar):
    p = minta()
    assert p.kode == 200 and p.jalur_kirim == "tautan"
    assert "Cek email Ayah/Bunda" in p.teks and ISI_TERKIRIM in p.teks
    assert "Belum masuk dalam 10 menit? Cek folder Spam, atau chat admin." in p.teks
    assert 'href="/lupa-sandi"' in p.teks and 'href="/masuk"' in p.teks
    assert WA_A not in p.teks and SUREL_A not in p.teks and "•••" not in p.teks
    assert baca_semua("SELECT status FROM kiriman WHERE jenis = 'sandi'") == [("antre",)]
    assert jam_laju_dan_latar.latar == [1]


@pytest.mark.parametrize("keadaan", ["asing", "menunggu", "berhenti", "tanpa-email", "batas"])
def test_jawaban_byte_identik_untuk_semua_keadaan(keluarga, jam_laju_dan_latar, keadaan):
    dikenal = minta()
    wa = WA_B if keadaan == "asing" else WA_A
    if keadaan == "menunggu":
        daftar_alamat(AKUN_A, SUREL_B)
    elif keadaan == "berhenti":
        alamat.berhenti_akun(AKUN_A, waktu())
    elif keadaan == "tanpa-email":
        alamat.hapus(AKUN_A)
    elif keadaan == "batas":
        for _ in range(2):
            minta()
    sebelum = keadaan_db()
    jam_laju_dan_latar.latar.clear()
    lain = minta(wa)
    assert (lain.kode, lain.isi, lain.jalur_kirim) == (dikenal.kode, dikenal.isi, dikenal.jalur_kirim)
    assert keadaan_db() == sebelum and jam_laju_dan_latar.latar == [1]


@pytest.mark.parametrize("form", [{}, {"wa": WA_A, "email": SUREL_B}, {"email": SUREL_A}, [("wa", WA_A), ("wa", WA_B)]])
def test_minta_hanya_menerima_satu_kolom_wa(keluarga, jam_laju_dan_latar, form):
    sebelum = keadaan_db()
    assert post(RUTE_MINTA, form).kode == 400
    assert keadaan_db() == sebelum and jam_laju_dan_latar.latar == []


@pytest.mark.parametrize("wa", ["", "abc", '"><script>x</script>', "12"])
def test_nomor_tidak_sah_400_tanpa_dipantulkan(keluarga, wa):
    p = minta(wa)
    assert p.kode == 400 and "Nomor WhatsApp belum sah. Periksa lagi penulisannya." in p.teks
    assert "<script>x" not in p.teks and "&lt;script&gt;x" not in p.teks


def test_lima_permintaan_per_ip_lalu_429(keluarga, jam_laju_dan_latar):
    for _ in range(5):
        assert minta(WA_B).kode == 200
    jam_laju_dan_latar.latar.clear()
    p = minta()
    assert p.kode == 429 and jam_laju_dan_latar.latar == []
    assert baca_semua("SELECT 1 FROM kiriman WHERE jenis = 'sandi'") == []
    assert minta(ip="198.51.100.7").kode == 200


def test_tanpa_kunci_email_503_menyuruh_chat_admin(keluarga, monkeypatch, jam_laju_dan_latar):
    monkeypatch.delenv("RESEND_API_KEY")
    sebelum = keadaan_db()
    p = minta()
    assert p.kode == 503 and "admin" in p.teks and 'href="/lupa-sandi"' in p.teks
    assert keadaan_db() == sebelum and jam_laju_dan_latar.latar == []


@pytest.mark.parametrize("wa", [WA_A, WA_B])
def test_db_email_rusak_503_sama_untuk_semua_nomor(keluarga, caplog, wa):
    keluarga.db.write_bytes(b"bukan sqlite sama sekali" * 8)
    with caplog.at_level(logging.WARNING):
        p = minta(wa)
    assert p.kode == 503 and "Coba lagi sebentar lagi." in p.teks
    assert "GalatSurelOrtu" in caplog.text and wa not in caplog.text


# ── Tautan: GET ─────────────────────────────────────────────────────────


def test_get_tautan_berlaku_menampilkan_form_tanpa_mengubah_db(keluarga):
    token = _token()
    sebelum = keluarga.db.read_bytes()
    p = get(_jalur(token))
    assert p.kode == 200 and p.jalur_kirim == "tautan"
    assert 'method="post" action="%s"' % _jalur(token) in p.teks
    assert 'name="sandi_baru"' in p.teks and 'name="sandi_ulang"' in p.teks
    assert p.teks.count('type="password"') == 2
    assert keluarga.db.read_bytes() == sebelum


@pytest.mark.parametrize("keadaan", ["asing", "bentuk-salah", "kedaluwarsa", "bekas", "sandi-diganti", "alamat-ganti"])
def test_tautan_tidak_berlaku_dijawab_sama(keluarga, jam_laju_dan_latar, keadaan):
    acuan = get(_jalur("a" * 64))
    token = _token()
    if keadaan == "asing":
        token = "b" * 64
    elif keadaan == "bentuk-salah":
        token = '"><script>'
    elif keadaan == "kedaluwarsa":
        jam_laju_dan_latar.kini = waktu(menit=60)
    elif keadaan == "bekas":
        assert ganti(token).kode == 200
    elif keadaan == "sandi-diganti":
        auth.setel_sandi_orang_tua(AKUN_A, "sandi-lain-sintetis")
    else:
        alamat.simpan(AKUN_A, SUREL_B, waktu(menit=1))
    for p in (get(_jalur(token)), ganti(token, "sandi-penyerang-sintetis")):
        assert (p.kode, p.isi) == (404, acuan.isi)
    assert "Tautan ini sudah tidak berlaku" in acuan.teks and 'href="/lupa-sandi"' in acuan.teks
    assert not _masuk("sandi-penyerang-sintetis")


def test_tebakan_tautan_dibatasi_per_ip(keluarga):
    token = _token()
    for n in range(5):
        assert get(_jalur("%064x" % n)).kode == 404
    assert get(_jalur(token)).kode == 429 and ganti(token).kode == 429
    assert _masuk(SANDI_LAMA)
    assert ganti(token, ip="198.51.100.7").kode == 200


# ── Tautan: POST ────────────────────────────────────────────────────────


def test_post_mengganti_sandi_tanpa_kuki(keluarga):
    p = ganti(_token())
    assert p.kode == 200 and "Sandi sudah diganti" in p.teks
    assert "Masuk lagi dengan nomor WhatsApp dan sandi baru. Perangkat lain sudah dikeluarkan." in p.teks
    assert 'href="/masuk"' in p.teks and p.tujuan is None and SANDI_BARU not in p.teks
    assert _masuk(SANDI_BARU) and not _masuk(SANDI_LAMA)


def test_sandi_4096_karakter_diterima(keluarga):
    panjang = "&=%+ " * 819 + "z"
    assert len(panjang) == 4096
    assert ganti(_token(), panjang).kode == 200 and _masuk(panjang)


@pytest.mark.parametrize("baru, ulang, pesan", [
    ("pendek7", None, "Sandi baru minimal 8 karakter."),
    ("x" * 4097, None, "Sandi baru maksimal 4096 karakter."),
    (SANDI_BARU, "beda-sintetis-123", "Ulangan sandi baru belum sama."),
])
def test_isian_salah_400_tanpa_memantulkan_atau_menghabiskan_token(keluarga, baru, ulang, pesan):
    token = _token()
    p = ganti(token, baru, ulang)
    assert p.kode == 400 and pesan in p.teks and 'name="sandi_baru"' in p.teks
    assert baru not in p.teks and (ulang or baru) not in p.teks
    assert _masuk(SANDI_LAMA) and ganti(token).kode == 200


@pytest.mark.parametrize("form", [
    {}, {"sandi_baru": SANDI_BARU}, {"sandi_baru": SANDI_BARU, "sandi_ulang": SANDI_BARU, "id_akun": AKUN_B},
    {"sandi": SANDI_BARU},
])
def test_kolom_asing_atau_kurang_ditolak(keluarga, form):
    token = _token()
    assert post(_jalur(token), form).kode == 400
    assert _masuk(SANDI_LAMA) and sandi.periksa(token, waktu())


def test_tubuh_terlalu_besar_ditolak(keluarga):
    token = _token()
    assert ganti(token, "x" * 40_000).kode == 400
    assert _masuk(SANDI_LAMA) and sandi.periksa(token, waktu())


def test_dua_post_serempak_satu_menang(keluarga):
    token = _token()
    mulai, kode = threading.Barrier(2), []

    def jalan(n):
        mulai.wait()
        kode.append(ganti(token, "sandi-serempak-%d" % n, ip="198.51.100.%d" % n).kode)

    benang = [threading.Thread(target=jalan, args=(n,)) for n in range(2)]
    for t in benang:
        t.start()
    for t in benang:
        t.join(20)
    assert sorted(kode) == [200, 404]


def test_log_rute_tanpa_token_nomor_alamat_atau_sandi(keluarga, caplog):
    with caplog.at_level(logging.DEBUG):
        minta()
        token = _token()
        get(_jalur(token))
        ganti(token)
        ganti(token)
    assert caplog.text
    for rahasia in (token, WA_A, WA_A[2:], SUREL_A, AKUN_A, SANDI_BARU):
        assert rahasia not in caplog.text


@pytest.mark.parametrize("jalur", ["/surel/sandi", "/surel/sandi/a/b", "/surel/lupa-sandi/x"])
def test_jalur_lain_bukan_milik_modul_ini(lingkungan, jalur):
    assert http.tangani_get(Penangan(), jalur) is False
    assert http.tangani_post(Penangan(form={}), jalur) is False
