"""Rute HTTP murid Latihan Harian (`/murid/latihan-harian...`).

Kontrak dengan `web.py` (pola `contest_http`/`pesanan_murid_http`): `tangani_get(penangan, jalur, jalur_penuh)` dan
`tangani_post(penangan, jalur)` mengembalikan True bila jalur milik modul ini dan sudah dijawab, False bila bukan atau
sakelar `LATIHAN_HARIAN` mati (`akses_harian.aktif()`), sehingga `student_http` menjawab seperti jalur murid tak
dikenal (404 identik). Dipanggil sebelum `_lolos_sandi`; POST sesudah `_asal_sama_post` di dispatcher.

Rute:
- GET  `/murid/latihan-harian`                  beranda tingkat (saran, lanjutkan sesi, atau jatah habis)
- POST `/murid/latihan-harian/mulai`            form `tingkat`; mulai/lanjutkan -> 303 ke soal
- POST `/murid/latihan-harian/ganti`            form `token`, `sesi`; buang sesi berjalan TANPA jawaban -> 303 ke beranda
- GET  `/murid/latihan-harian/sesi/<id>?no=<n>` soal ke-n (tanpa kunci/pembahasan bila belum dijawab)
- POST `/murid/latihan-harian/sesi/<id>/jawab`  form `no`, `pilihan`; mengunci jawaban -> 303 ke soal yang sama
- GET  `/murid/latihan-harian/sesi/<id>/ringkasan` hasil (jumlah benar dari 10, tanpa peringkat)

Palang: `siswa_id` HANYA dari sesi server (`students.siswa_dari_akun`); id sesi/nomor dari URL hanya dipakai bersama
`siswa_id` itu. Sesi anak lain, id tak ada, id bukan angka, nomor di luar sesi, dan soal yang belum gilirannya
semuanya = 404 byte-identik dengan jalur tak dikenal, tanpa efek samping. Waktu dari jam server (`_sekarang`).
Jawab kedua untuk soal yang sama tidak mengubah apa pun dan dialihkan kembali ke soal itu (aman untuk klik ganda).
Jatah gratis habis saat mulai = 303 ke beranda tanpa menulis; beranda menampilkan pesan ramah.
Ganti latihan memakai token form (akun+sesi+aksi) dan hanya membuang sesi berjalan tanpa jawaban milik anak sesi;
sesi berjawaban atau milik anak lain = 404 identik tanpa efek (lihat `harian_ganti`).
Selain itu tanpa token form: pola murid yang ada (cookie SameSite + `_asal_sama_post`), seperti `contest_http`.
"""
from __future__ import annotations

import html
import re
import time
import urllib.parse
from typing import Dict, Optional

import akses_harian
import daftar_anak_gate
import database
import harian_beruntun
import harian_ganti
import harian_latihan_store as hs
import harian_pages as P
import harian_rakit
import harian_kunci_store
import harian_tingkat as ht
import harian_waktu
import pesanan_http
import ulangi_http
import xp_bonus
import xp_level
from support_pages import halaman_pesan_murid as _halaman

DASAR = P.DASAR
MAKS_DIGIT_ID = 12
_POLA_ID = re.compile(r"[0-9]{1,%d}" % MAKS_DIGIT_ID)
_POLA_NOMOR = re.compile(r"[0-9]{1,2}")
_GET_AWAL, _GET_SESI, _GET_RINGKASAN = "awal", "sesi", "ringkasan"
_POST_MULAI, _POST_JAWAB, _POST_GANTI = "mulai", "jawab", "ganti"
KOLOM_MULAI = frozenset({"tingkat"})
KOLOM_JAWAB = frozenset({"no", "pilihan"})
KOLOM_GANTI = frozenset({"token", "sesi"})


class _TidakAda(Exception):
    """Bentuk rute dikenal tetapi id/nomor tak sah; dijawab 404 yang sama dengan jalur tak dikenal."""


class _KelasBukanSaran(Exception):
    """Anak gratis mencoba memulai kelas selain saran (P5 5c); dialihkan ke layar awal tanpa menulis apa pun."""


def _sekarang() -> int:
    return int(time.time())


def _kenali(jalur: str, method: str) -> Optional[tuple]:
    """(nama rute, id sesi mentah atau None) bila jalur milik modul ini, selain itu None."""
    bagian = jalur.split("/")
    if bagian[:3] != ["", "murid", "latihan-harian"]:
        return None
    sisa = bagian[3:]
    if method == "GET":
        if sisa == []:
            return _GET_AWAL, None
        if len(sisa) == 2 and sisa[0] == "sesi":
            return _GET_SESI, sisa[1]
        if len(sisa) == 3 and sisa[0] == "sesi" and sisa[2] == "ringkasan":
            return _GET_RINGKASAN, sisa[1]
        return None
    if sisa == ["mulai"]:
        return _POST_MULAI, None
    if sisa == ["ganti"]:
        return _POST_GANTI, None
    if len(sisa) == 3 and sisa[0] == "sesi" and sisa[2] == "jawab":
        return _POST_JAWAB, sisa[1]
    return None


def _angka(pola: re.Pattern, mentah) -> int:
    if not isinstance(mentah, str) or pola.fullmatch(mentah) is None:
        raise _TidakAda(mentah)
    return int(mentah)


def _alihkan(penangan, tujuan: str) -> None:
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Content-Length", "0")
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("Referrer-Policy", "no-referrer")
    penangan.end_headers()


def _tidak_ada(penangan) -> None:
    penangan._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)


def _tolak_masuk(penangan) -> None:
    from student_http import alamat_masuk_murid
    penangan.send_response(303)
    penangan.send_header("Location", alamat_masuk_murid(penangan))
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _belum_terhubung(penangan, pengguna: str) -> None:
    penangan._kirim(_halaman(
        "Belum terhubung",
        f"<h1>Halo, {html.escape(pengguna)}</h1>"
        "<p>Akunmu belum dihubungkan ke daftar siswa. Minta gurumu menyiapkannya.</p>"))


# --- GET -----------------------------------------------------------------------------------------

def _rute_ulangi(jalur: str, method: str) -> Optional[tuple]:
    """Rute `/ulangi...` (Fase E) bila `LATIHAN_HARIAN` hidup; None bila bukan rute ulangi atau sakelar itu mati."""
    rute = ulangi_http.kenali(jalur, method)
    if rute is None or not akses_harian.aktif() or not ulangi_http.aktif():
        return None
    return rute


def _get_ulangi(penangan, rute: tuple, jalur_penuh: str) -> None:
    import students

    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        return _tolak_masuk(penangan)
    try:
        with database.buka() as kon:
            siswa_id = students.siswa_dari_akun(kon, kredensial[0])
            if siswa_id is None:
                return _belum_terhubung(penangan, kredensial[0])
            ulangi_http.jalankan_get(penangan, kon, siswa_id, rute, jalur_penuh, _modul())
    except (_TidakAda, hs.HarianTidakDitemukan):
        _tidak_ada(penangan)


def _modul():
    import sys
    return sys.modules[__name__]


def tangani_get(penangan, jalur: str, jalur_penuh: str = "") -> bool:
    """GET `/murid/latihan-harian...`; False bila bukan milik modul atau sakelar mati."""
    ulangi = _rute_ulangi(jalur, "GET")
    if ulangi is not None:
        _get_ulangi(penangan, ulangi, jalur_penuh)
        return True
    rute = _kenali(jalur, "GET")
    if rute is None or not akses_harian.aktif():
        return False
    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        _tolak_masuk(penangan)
        return True
    try:
        _jalankan_get(penangan, kredensial[0], rute, jalur_penuh)
    except (_TidakAda, hs.HarianTidakDitemukan):
        _tidak_ada(penangan)
    return True


def _jalankan_get(penangan, pengguna: str, rute: tuple, jalur_penuh: str) -> None:
    import students

    with database.buka() as kon:
        siswa_id = students.siswa_dari_akun(kon, pengguna)
        if siswa_id is None:
            return _belum_terhubung(penangan, pengguna)
        nama, id_mentah = rute
        if nama == _GET_AWAL:
            return _get_awal(penangan, kon, siswa_id)
        sesi = hs.ambil_sesi(kon, siswa_id, _angka(_POLA_ID, id_mentah))
        if nama == _GET_RINGKASAN:
            return _get_ringkasan(penangan, kon, siswa_id, sesi)
        return _get_soal(penangan, kon, siswa_id, sesi, jalur_penuh)


def _ada_halaman_ortu() -> bool:
    """Bendera tampilan: halaman orang tua hanya ada bila sakelar DAFTAR_AKUN_ANAK hidup (sama dengan
    `orang_tua_http.tersedia()`, dibaca langsung dari gerbangnya agar tak ada impor melingkar). Bukan gerbang akses."""
    return daftar_anak_gate.aktif()


def _get_awal(penangan, kon, siswa_id: int) -> None:
    sekarang = _sekarang()
    berjalan = hs.sesi_berjalan(kon, siswa_id)
    kuota = hs.kuota(kon, siswa_id, sekarang)
    habis = kuota.habis
    principal = penangan._principal()
    token_ganti = (pesanan_http.buat_token(principal, penangan._ambil_token(), P.AKSI_GANTI)
                   if principal is not None and berjalan is not None and berjalan.terjawab == 0 else "")
    saran = ht.saran_tingkat(kon, siswa_id)
    penangan._kirim_privat(P.halaman_beranda(berjalan, habis, saran,
                                             hs.tingkat_terakhir(kon, siswa_id), ada_ortu=_ada_halaman_ortu(),
                                             kunci=harian_kunci_store.kunci_untuk(kon, siswa_id),
                                             token_ganti=token_ganti,
                                             kartu_ulangi=ulangi_http.kartu_layar_awal(kon, siswa_id),
                                             batasi_saran=not kuota.akses.tanpa_batas,
                                             skor_cek=ht.skor_cek(kon, siswa_id, saran)))


def _nomor_dari_query(jalur_penuh: str) -> Optional[int]:
    pasangan = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query, keep_blank_values=True)
    if "no" not in pasangan:
        return None
    if len(pasangan["no"]) != 1:
        raise _TidakAda("no")
    return _angka(_POLA_NOMOR, pasangan["no"][0])


def _get_soal(penangan, kon, siswa_id: int, sesi: hs.SesiRingkas, jalur_penuh: str) -> None:
    nomor = _nomor_dari_query(jalur_penuh)
    if nomor is None:
        if not sesi.berjalan:
            return _alihkan(penangan, P.alamat_ringkasan(sesi.id))
        nomor = sesi.nomor_berikut
    soal, umpan = hs.muat_soal(kon, siswa_id, sesi.id, nomor)
    beruntun = harian_beruntun.hitung(kon, sesi.id, nomor, umpan.benar) if umpan is not None else 1
    penangan._kirim_privat(P.halaman_soal(sesi.id, sesi.tingkat, soal, umpan, sesi.terjawab, beruntun))


def _get_ringkasan(penangan, kon, siswa_id: int, sesi: hs.SesiRingkas) -> None:
    ringkas = hs.ringkasan_sesi(kon, siswa_id, sesi.id)
    if ringkas is None:
        return _alihkan(penangan, P.alamat_sesi(sesi.id, sesi.nomor_berikut))
    kuota = hs.kuota(kon, siswa_id, _sekarang())
    tanpa_batas = kuota.akses.tanpa_batas
    penangan._kirim_privat(P.halaman_ringkasan(ringkas, tampil_ajakan_ortu=_ada_halaman_ortu() and not tanpa_batas,
                                               ulangi_aktif=ulangi_http.aktif(), jatah_habis=kuota.habis,
                                               boleh_ulangi=ulangi_http.langganan(kon, siswa_id)))


# --- permukaan lain: kartu beranda murid dan ringkasan halaman orang tua --------------------------

_KODE_OSN = (ht.KODE_OSN_PEMULA, ht.KODE_OSN_LANJUT)


def _perlu_kartu_osn(terakhir: Optional[str]) -> bool:
    """Kartu Tantangan OSN tampil kecuali tingkat terakhir anak sudah Tantangan OSN (entri OSN di beranda tidak ganda)."""
    return terakhir not in _KODE_OSN


def _boleh_mulai_osn(kon, siswa_id: int) -> bool:
    """Kartu Tantangan OSN tampil hanya bila pilihan OSN bisa dimulai. Kunci guru menang atas pilihan anak (kunci kelas
    membuat OSN tidak bisa dipilih); tanpa kunci, anak gratis hanya boleh kelas saran."""
    kunci = harian_kunci_store.kunci_untuk(kon, siswa_id)
    if kunci is not None:
        return kunci in _KODE_OSN
    tanpa_batas = akses_harian.akses(kon, siswa_id, harian_waktu.kini_baku(_sekarang())).tanpa_batas
    return any(ht.boleh_dimulai(kon, siswa_id, kode, tanpa_batas) for kode in _KODE_OSN)


def kartu_beranda_untuk(kon, siswa_id: int) -> str:
    """Kartu "Latihan Harian" untuk beranda murid; "" (tanpa kartu) bila sakelar mati. Hanya membaca."""
    if not akses_harian.aktif():
        return ""
    sekarang = _sekarang()
    terakhir = hs.tingkat_terakhir(kon, siswa_id)
    kartu_osn = P.kartu_tantangan_osn() if _perlu_kartu_osn(terakhir) and _boleh_mulai_osn(kon, siswa_id) else ""
    return P.kartu_beranda(hs.sesi_berjalan(kon, siswa_id), terakhir,
                           hs.kuota(kon, siswa_id, sekarang).habis,
                           hs.hari_latihan(kon, siswa_id, harian_waktu.pekan_wib(sekarang), sekarang)) \
        + kartu_osn \
        + P.kartu_beruntun(harian_beruntun.hari(kon, siswa_id, sekarang)) \
        + xp_level.kartu_beranda(xp_level.untuk(kon, siswa_id)) \
        + xp_bonus.kartu_beranda(kon, siswa_id, sekarang)


def kartu_ringkas_les(kon, siswa_id: int) -> str:
    """Kartu ringkas "Latihan Harian" untuk beranda anak les; "" bila sakelar mati. Hanya membaca."""
    if not akses_harian.aktif():
        return ""
    kini = _sekarang()
    pekan = hs.hari_latihan(kon, siswa_id, harian_waktu.pekan_wib(kini), kini)
    return P.kartu_ringkas_les(hs.tingkat_terakhir(kon, siswa_id), pekan)


def promo_beranda_untuk(kon, siswa_id: int, ada_halaman_orang_tua: bool) -> str:
    """Kartu ajakan "Latihan tanpa batas" di beranda anak (E1) bila belum tanpa batas; "" bila tak berlaku.

    Syarat: sakelar Latihan Harian hidup, halaman orang tua tersedia (tautan ajakan), dan anak belum punya akses tanpa
    batas (langganan/les/paket kelas lunas). Hanya tampilan; gerbang akses tetap di `akses_harian`.
    """
    if not akses_harian.aktif() or not ada_halaman_orang_tua:
        return ""
    akses = akses_harian.akses(kon, siswa_id, harian_waktu.kini_baku(_sekarang()))
    return "" if akses.tanpa_batas else P.kartu_ajakan_langganan()


def ringkasan_untuk_orang_tua(kon, siswa_id: int) -> Optional[hs.RingkasanHarian]:
    """Angka aktivitas 7 hari untuk halaman orang tua; None (tanpa kartu) bila sakelar mati. Hanya membaca."""
    if not akses_harian.aktif():
        return None
    return hs.ringkasan_harian(kon, siswa_id, _sekarang())


def xp_untuk_orang_tua(kon, siswa_id: int):
    """XP/Level anak untuk kartu Latihan Harian halaman orang tua; None bila sakelar mati. Hanya membaca."""
    if not akses_harian.aktif():
        return None
    return xp_level.untuk(kon, siswa_id)


# --- POST ----------------------------------------------------------------------------------------

def _baca_isian(penangan, kolom_sah: frozenset) -> Optional[Dict[str, str]]:
    """Form urlencoded kecil dengan tepat kolom `kolom_sah`; None bila penolakan sudah dikirim."""
    from kontak_http import _baca_form
    isian = _baca_form(penangan)
    if isian is None or set(isian) != kolom_sah:
        penangan._tolak_isian()
        return None
    return isian


def _post_ulangi(penangan, rute: tuple) -> None:
    import students

    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        return penangan._kirim(_halaman("Perlu masuk", "<h1>Halaman murid</h1>"), 401)
    nama, id_mentah = rute
    isian = _baca_isian(penangan, ulangi_http.KOLOM_MULAI if nama == "mulai" else ulangi_http.KOLOM_JAWAB)
    if isian is None:
        return None
    try:
        with database.buka() as kon:
            kon.execute("BEGIN IMMEDIATE")
            siswa_id = students.siswa_dari_akun(kon, kredensial[0])
            if siswa_id is None:
                raise _TidakAda(kredensial[0])
            if nama == "mulai":
                tujuan = ulangi_http.post_mulai(penangan, kon, siswa_id, _modul())
            else:
                tujuan = ulangi_http.post_jawab(penangan, kon, siswa_id, _angka(_POLA_ID, id_mentah), isian, _modul())
    except (_TidakAda, hs.HarianTidakDitemukan):
        return _tidak_ada(penangan)
    except hs.PilihanTidakSah:
        return penangan._tolak_isian()
    _alihkan(penangan, tujuan)


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/murid/latihan-harian/{mulai,sesi/<id>/jawab}`; False bila bukan milik modul atau sakelar mati."""
    ulangi = _rute_ulangi(jalur, "POST")
    if ulangi is not None:
        _post_ulangi(penangan, ulangi)
        return True
    rute = _kenali(jalur, "POST")
    if rute is None or not akses_harian.aktif():
        return False
    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        penangan._kirim(_halaman("Perlu masuk", "<h1>Halaman murid</h1>"), 401)
        return True
    nama, id_mentah = rute
    if nama == _POST_GANTI:
        isian = _baca_isian(penangan, KOLOM_GANTI)
        if isian is None:
            return True
        try:
            _post_ganti(penangan, kredensial[0], isian)
        except (_TidakAda, hs.HarianTidakDitemukan):
            _tidak_ada(penangan)
        return True
    isian = _baca_isian(penangan, KOLOM_MULAI if nama == _POST_MULAI else KOLOM_JAWAB)
    if isian is None:
        return True
    try:
        if nama == _POST_MULAI:
            _post_mulai(penangan, kredensial[0], isian)
        else:
            _post_jawab(penangan, kredensial[0], _angka(_POLA_ID, id_mentah), isian)
    except (_TidakAda, hs.HarianTidakDitemukan):
        _tidak_ada(penangan)
    return True


def _kelas_dilarang(kon, siswa_id: int, kode: str) -> bool:
    """P5 5c: anak gratis hanya boleh MULAI kelas saran (ditegakkan di POST, bukan hanya di tampilan). Sesi berjalan tetap
    dilanjutkan (bukan memulai) dan kunci tingkat dari guru tidak dibatasi."""
    if harian_kunci_store.kunci_untuk(kon, siswa_id) is not None or hs.sesi_berjalan(kon, siswa_id) is not None:
        return False
    return not ht.boleh_dimulai(kon, siswa_id, kode, hs.kuota(kon, siswa_id, _sekarang()).akses.tanpa_batas)


def _post_mulai(penangan, pengguna: str, isian: Dict[str, str]) -> None:
    import students

    tujuan = None
    try:
        with database.buka() as kon:
            kon.execute("BEGIN IMMEDIATE")
            siswa_id = students.siswa_dari_akun(kon, pengguna)
            if siswa_id is None:
                raise _TidakAda(pengguna)
            # Fase 7-1: kunci guru mengalahkan nilai form. Tingkat asing tidak pernah dipakai.
            if _kelas_dilarang(kon, siswa_id, isian["tingkat"]):
                raise _KelasBukanSaran(isian["tingkat"])
            kode = harian_kunci_store.kunci_untuk(kon, siswa_id) or isian["tingkat"]
            sesi, _baru = hs.mulai(kon, siswa_id, kode, _sekarang())
            tujuan = P.alamat_sesi(sesi.id, sesi.nomor_berikut)
    except hs.TingkatTidakSah:
        return penangan._tolak_isian()
    except (hs.BatasGratisHabis, _KelasBukanSaran):
        return _alihkan(penangan, P.ALAMAT_AWAL)
    except harian_rakit.TingkatKosong:
        return penangan._kirim_privat(P.halaman_gagal_siapkan(), 503)
    _alihkan(penangan, tujuan)


def _post_ganti(penangan, pengguna: str, isian: Dict[str, str]) -> None:
    """Buang sesi berjalan tanpa jawaban milik anak sesi; token CSRF terikat akun+sesi+aksi wajib."""
    import students

    principal = pesanan_http.principal_murid(penangan)
    if principal is None or not pesanan_http.token_sah(
            principal, penangan._ambil_token(), P.AKSI_GANTI, isian["token"]):
        return penangan._tolak_isian(403)
    sesi_id = _angka(_POLA_ID, isian["sesi"])
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        siswa_id = students.siswa_dari_akun(kon, pengguna)
        if siswa_id is None:
            raise _TidakAda(pengguna)
        harian_ganti.buang_sesi_kosong(kon, siswa_id, sesi_id)
    _alihkan(penangan, P.ALAMAT_AWAL)


def _post_jawab(penangan, pengguna: str, sesi_id: int, isian: Dict[str, str]) -> None:
    import students

    nomor = _angka(_POLA_NOMOR, isian["no"])
    sekarang = _sekarang()  # satu waktu untuk jawaban dan bonus (cegah beda hari di tengah malam WIB)
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        siswa_id = students.siswa_dari_akun(kon, pengguna)
        if siswa_id is None:
            raise _TidakAda(pengguna)
        try:
            hasil = hs.jawab(kon, siswa_id, sesi_id, nomor, isian["pilihan"], sekarang)
        except hs.PilihanTidakSah:
            return penangan._tolak_isian()
        if hasil.selesai:
            xp_bonus.catat_bila_tercapai(kon, siswa_id, sekarang)
    _alihkan(penangan, P.alamat_sesi(sesi_id, nomor))
