"""Rute admin jadwal Paket Belajar: kelompok Mini Class, penempatan, dan delapan pertemuan.

Dijawab `admin_http` sebelum palang guru; anonim/guru menerima 404 yang sama. Rute ini TIDAK bergantung pada
sakelar `PAKET_BELAJAR` (admin tetap bisa menyiapkan operasional), tetapi hanya tersedia setelah `jadwal_*`
dimigrasikan. Aksi memakai CSRF + tinjauan bertanda tangan (tanpa sandi ulang: penjadwalan bukan aksi uang);
`admin_id` dari principal sesi, `order_id`/`kelompok_id` dari tinjauan, dan `pertemuan_id` diverifikasi milik
induk yang ditandatangani. Semua galat dipetakan ke pesan tetap tanpa data.
"""
from __future__ import annotations

import logging
import sqlite3

import admin_guru_akun
import admin_http as h
import admin_pembayaran_semua as bayar_semua
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_security
import admin_store
import auth
import database
import guru_jadwal_tetap_peringatan as tetap
import jadwal_admin_pages as ui
import jadwal_dasar as jd
import jadwal_admin_baca
import jadwal_bentrok_baca as bentrok_baca
import jadwal_kehadiran_baca as jkb
import jadwal_lepas
import jadwal_mini_aksi
import jadwal_private_dasar as dsr
import jadwal_tunggu_mini as jtg
import kelas_dasar as dasar
import jadwal_store as js
import jadwal_tautan as jt
import pesanan
import pesanan_alur as alur

AKSI_BUAT = "jadwal_kelompok_buat"
AKSI_UBAH = "jadwal_kelompok_ubah"
AKSI_TEMPATKAN = "jadwal_tempatkan"
AKSI_LEPAS = "jadwal_lepas"
AKSI_SESI_UBAH = "jadwal_pertemuan_ubah"
AKSI_SESI_BATAL = "jadwal_pertemuan_batal"
AKSI_TUNGGU_HAPUS = "jadwal_tunggu_hapus"
AKSI_PINDAH = "jadwal_pindah"
RUTE_KELOMPOK = ui.RUTE_KELOMPOK
RUTE_TUNGGU_HAPUS = ui.RUTE_TUNGGU_HAPUS
RUTE_PENEMPATAN = "/admin/kelas/penempatan"
RUTE_LEPAS = "/admin/kelas/penempatan/lepas"
RUTE_PINDAH = ui.RUTE_PINDAH
RUTE_PERTEMUAN = "/admin/kelas/pertemuan"
RUTE_PERTEMUAN_BATAL = "/admin/kelas/pertemuan/batal"
COPY_KONFLIK = ("Jadwal tidak dapat disimpan: kelompok mungkin penuh, sudah selesai, sudah ditutup (dua pertemuan "
                "pertama sudah berlangsung), atau kembar (nama dan waktu "
                "mulai sama), anak masih punya penempatan yang aksesnya belum berakhir, pertemuan order ini sudah "
                "pernah dijadwalkan, Private sudah mulai berlangsung (tidak bisa dilepas), atau paket belum aktif. "
                "Lepas penempatan lama / pilih kelompok lain. Bila ini form Lepas: penempatan sudah berubah sejak halaman "
                "dibuka, muat ulang halaman. Tidak ada yang diubah.")
COPY_ISIAN = ("Isian jadwal tidak sah: periksa nama, tautan Zoom/Google Meet, guru, kuota (1-5), tanggal, jam, dan dua hari "
              "pertemuan yang berbeda (tanggal mulai harus jatuh pada salah satunya); pertemuan "
              "tidak boleh sudah lewat atau melewati masa akses paket (delapan pertemuan memakan sekitar 24 hari). "
              "Tidak ada yang diubah.")
COPY_ISIAN_MINI = ("Isian penempatan Mini Class tidak sah: pilih kelompok yang tersedia. "
                   "Tidak ada yang diubah.")
COPY_ISIAN_PINDAH = ("Isian pindah kelompok tidak sah: pilih kelompok tujuan yang berbeda dari kelompok asal. "
                    "Tidak ada yang diubah.")
COPY_LAYANAN = "Jadwal belum siap di server. Coba lagi beberapa saat; tidak ada yang diubah."
MAKS_FIELD = 12
FIELD_BUAT = frozenset({"nama", "lokasi", "guru_id", "kuota", "tanggal", "jam"})
FIELD_BUAT_POLA = FIELD_BUAT | {"hari1", "hari2"}
_GALAT_LAYANAN = (admin_store.StoreBelumSiap, pesanan.PesananError, sqlite3.Error, OSError, ValueError)


def guru_map() -> dict:
    """Akun guru aktif (bukan orang tua alur lama): id -> nama pengguna. Akun nonaktif tidak bisa dipilih."""
    lama = admin_guru_akun.id_orang_tua_lama(auth.muat_sandi())
    return {a["id_akun"]: a["pengguna"] for a in auth.muat_akun()
            if a.get("peran") == "guru" and not a.get("dinonaktifkan") and a.get("id_akun")
            and a["id_akun"] not in lama}


def bentuk_token(penangan, principal, aksi_nama: str, isi: dict):
    """{csrf, tinjauan} untuk satu form, hanya untuk sesi cookie; selain itu None."""
    if principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    return {"csrf": h._csrf(akun, sesi),
            "tinjauan": admin_security.buat_tinjauan(akun, sesi, aksi_nama, isi)}


def _terima(penangan, principal, aksi_nama: str, maks: int = MAKS_FIELD):
    data = admin_security.baca_form(penangan, maksimum_field=maks)
    akun = h._akun_principal(principal)
    if akun is None:
        raise PermissionError("Identitas pengelola berubah.")
    sesi = h._wajib_cookie(penangan, principal)
    h._cek_csrf(akun, sesi, data.pop("csrf", None))
    tinjauan = admin_security.periksa_tinjauan(akun, sesi, data.pop("tinjauan", None))
    if tinjauan["aksi"] != aksi_nama or type(tinjauan["data"]) is not dict:
        raise PermissionError("Tinjauan tidak cocok.")
    return tinjauan, data


def _buka(*, tulis: bool = False):
    return js.buka(h._path_admin(), tulis_data=tulis)


def _kirim(penangan, principal, isi: str, kode: int = 200, *, judul: str = "Paket Belajar 1 Bulan",
           subjudul: str = "Kelompok, guru, tautan pertemuan, dan jadwal pertemuan.",
           aksi_header: str = "") -> None:
    if h._principal_admin(penangan) != principal:
        return h._tidak_ada(penangan)
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "kelas_belajar", isi, penangan=penangan, skrip=True, judul=judul,
        subjudul=subjudul, aksi_header=aksi_header, skrip_tambahan=ui.SKRIP_CEK_JADWAL), kode, skrip=True,
        skrip_tambahan=ui.SKRIP_CEK_JADWAL)


def _jalankan(penangan, fungsi, *, copy_isian: str = COPY_ISIAN) -> None:
    aksi.jalankan_aman(penangan, fungsi, copy_konflik=COPY_KONFLIK, copy_isian=copy_isian,
                       copy_layanan=COPY_LAYANAN)


def _angka(nilai, *, minimum=1, maksimum=5):
    if type(nilai) is not str or not nilai.isascii() or not nilai.isdigit():
        raise ValueError("angka tidak sah")
    angka = int(nilai)
    if not minimum <= angka <= maksimum:
        raise ValueError("angka tidak sah")
    return angka


def _guru_sah(guru: dict, nilai) -> str:
    kode = jd.periksa_guru_id(nilai)
    if kode not in guru:
        raise ValueError("guru tidak sah")
    return kode


# --- GET ------------------------------------------------------------------------------------

def siswa_per_order(kon, order_ids) -> dict:
    """{order_id: siswa_id} untuk order yang ada, satu query batch (tanpa N+1); id tak dikenal tidak masuk hasil."""
    ids = tuple(sorted(set(order_ids)))
    if not ids:
        return {}  # `IN ()` tidak sah di SQLite
    baris = kon.execute("SELECT id,siswa_id FROM kelas_order WHERE id IN (%s)" % ",".join("?" * len(ids)), ids)
    return {b["id"]: b["siswa_id"] for b in baris.fetchall() if b["siswa_id"] is not None}


def _daftar_tunggu(kon, kid: str):
    """Entri daftar tunggu kelompok, atau None bila berkas private tak terbaca (halaman admin tetap tampil)."""
    try:
        return jtg.daftar_admin(kon, kid)
    except (dsr.GalatJadwalPrivate, sqlite3.Error, OSError, ValueError):
        return None


def _kelas_anak_tunggu(siswa_ids) -> dict:
    """Kelas sekolah anak daftar tunggu dari profil_belajar di DB utama (baca-saja, seperti nama anak).
    Galat baca = tanpa kelas; halaman tetap tampil."""
    ids = sorted(set(siswa_ids))
    if not ids:
        return {}
    try:
        with database.buka() as kon:
            baris = kon.execute(
                "SELECT siswa_id,kelas_sekolah FROM profil_belajar WHERE siswa_id IN (%s)" % ",".join("?" * len(ids)),
                tuple(ids)).fetchall()
    except (sqlite3.Error, OSError) as galat:
        logging.getLogger(__name__).warning("kelas anak daftar tunggu tidak terbaca: %s", type(galat).__name__)
        return {}
    return {int(b["siswa_id"]): int(b["kelas_sekolah"]) for b in baris if b["kelas_sekolah"] is not None}


def _token_hapus_tunggu(penangan, principal, kid: str, entri) -> dict:
    """Token hapus per entri yang masih antre; tinjauan mengikat kelompok dan id entri. Tanpa entri terbaca = kosong."""
    if not entri:
        return {}
    return {x.id: bentuk_token(penangan, principal, AKSI_TUNGGU_HAPUS, {"kelompok_id": kid, "tunggu_id": x.id})
            for x in entri if not x.sudah_ditempatkan}


def _token_pindah(penangan, principal, kid: str, anggota, versi: dict) -> dict:
    """Token pindah per anggota; tinjauan mengikat order, kelompok asal, dan versi (`dibuat`) penempatan yang dilihat."""
    return {a["order_id"]: bentuk_token(penangan, principal, AKSI_PINDAH, {
        "order_id": a["order_id"], "kelompok_id": kid, "target_revisi": versi[a["order_id"]]})
        for a in anggota if a["order_id"] in versi}


def _token_tempatkan_tunggu(penangan, principal, entri) -> dict:
    """Token tempatkan (rute penempatan yang sudah ada) per entri yang masih antre; tinjauan mengikat order."""
    if not entri:
        return {}
    return {x.id: bentuk_token(penangan, principal, AKSI_TEMPATKAN, {"order_id": x.order_id})
            for x in entri if not x.sudah_ditempatkan}


def _tawaran_kursi(entri):
    """Status tawaran kursi (T4c-2) dari penanda WA di DB belajar. Sakelar antrean WA mati, tanpa entri antre, atau
    galat baca = None (halaman tetap tampil tanpa status)."""
    import database
    import wa_antrean
    import wa_antrean_aturan
    ids = [e.id for e in (entri or ()) if not e.sudah_ditempatkan]
    if not ids:
        return None
    try:
        if not wa_antrean_aturan.aktif():
            return None
        with database.buka() as kon:
            return wa_antrean.keadaan_kursi(kon, ids, alur.waktu_sekarang())
    except (sqlite3.Error, OSError, ValueError) as galat:
        logging.getLogger(__name__).warning("status tawaran kursi tidak terbaca: %s", type(galat).__name__)
        return None


def _get_kelompok(penangan, principal) -> None:
    if principal.metode != "cookie":
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    try:
        kueri = h._query(penangan, diizinkan={"id", "tab"})
        kid = jd.periksa_kelompok_id(kueri.get("id"))
        tab = kueri.get("tab", "pertemuan")
    except (ValueError, pesanan.PesananDataTidakSah):
        return h._tidak_ada(penangan)
    if tab not in ui.TAB_KELOMPOK_SAH:
        return h._tidak_ada(penangan)
    try:
        guru = guru_map()
        with _buka() as kon:
            detail = js.detail_kelompok(kon, kid)
            detail = {**detail, "sesi": bentrok_baca.tandai_sesi(kon, detail["sesi"])}
            entri = _daftar_tunggu(kon, kid)
            siswa_tunggu = siswa_per_order(kon, [x.order_id for x in entri or ()])
            kelompok_lain = jadwal_mini_aksi.daftar_kelompok(kon, alur.waktu_sekarang())
            versi = jadwal_mini_aksi.versi_penempatan(kon, kid)
        detail = {**detail, "sesi": tetap.tandai(detail["sesi"], detail["kelompok"]["guru_id"])}
        tokens = {
            "ubah": bentuk_token(penangan, principal, AKSI_UBAH, {"kelompok_id": kid}),
            "sesi_ubah": bentuk_token(penangan, principal, AKSI_SESI_UBAH, {"kelompok_id": kid}),
            "sesi_batal": bentuk_token(penangan, principal, AKSI_SESI_BATAL, {"kelompok_id": kid}),
            "hapus_tunggu": _token_hapus_tunggu(penangan, principal, kid, entri),
            "pindah": _token_pindah(penangan, principal, kid, detail["anggota"], versi),
            "tempatkan_tunggu": _token_tempatkan_tunggu(penangan, principal, entri),
        }
    except jd.JadwalTidakDitemukan:
        return h._tidak_ada(penangan)
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_LAYANAN:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    nama_anak = bayar_semua.nama_anak(frozenset(a["siswa_id"] for a in detail["anggota"])
                                      | frozenset(siswa_tunggu.values()))
    kelas_tunggu = _kelas_anak_tunggu(siswa_tunggu.values())
    kehadiran = jkb.kehadiran_pertemuan(detail["kelompok"]["id"], detail["sesi"],
                                        [a["siswa_id"] for a in detail["anggota"]], alur.waktu_sekarang())
    kini = dasar.ke_baku(alur.waktu_sekarang())
    status = jadwal_admin_baca.status_anggota(kid, detail["sesi"], detail["anggota"], kini)
    jadwal = ui.jadwal_ringkas(next((k for k in kelompok_lain if k["id"] == kid), {}))
    _kirim(penangan, principal, ui.halaman_kelompok(detail, guru, tokens, kini=alur.waktu_sekarang(),
                                                   tunggu=entri, nama_anak=nama_anak, tab=tab,
                                                   siswa_tunggu=siswa_tunggu, kelas_anak=kelas_tunggu, kelompok_lain=kelompok_lain,
                                                   tawaran=_tawaran_kursi(entri), kehadiran=kehadiran,
                                                   status_anggota=status),
           judul=detail["kelompok"]["nama"], subjudul=ui.subjudul_kelompok(detail["kelompok"], guru,
                                                                          detail["terisi"], jadwal),
           aksi_header=ui.aksi_ubah_kelompok(tokens["ubah"], detail["kelompok"], guru, alur.waktu_sekarang()))


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE_KELOMPOK:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _get_kelompok(penangan, principal)
    return True


# --- POST -----------------------------------------------------------------------------------

# Field/kolom `lokasi` kelompok Mini menyimpan TAUTAN meeting Zoom/Google Meet (keputusan Pemilik 25 Nov 2026,
# tanpa lokasi fisik). Nama field HTTP tetap `lokasi` agar whitelist dan wajib_field tidak berubah.
def _buat(penangan, principal) -> None:
    _tinjauan, data = _terima(penangan, principal, AKSI_BUAT)
    dengan_pola = "hari1" in data or "hari2" in data
    aksi.wajib_field(data, FIELD_BUAT_POLA if dengan_pola else FIELD_BUAT)
    tautan = jt.periksa_tautan_meeting(data["lokasi"])
    guru = guru_map()
    dasar_isi = dict(nama=data["nama"], lokasi=tautan, guru_id=_guru_sah(guru, data["guru_id"]),
                     kuota=_angka(data["kuota"]), tanggal=data["tanggal"], jam=data["jam"],
                     sekarang=alur.waktu_sekarang())
    with _buka(tulis=True) as kon:
        if dengan_pola:
            kid = jadwal_mini_aksi.buat_kelompok_pola(
                kon, principal.id_akun, hari1=_angka(data["hari1"], minimum=0, maksimum=6),
                hari2=_angka(data["hari2"], minimum=0, maksimum=6), **dasar_isi)
        else:
            kid = js.buat_kelompok(kon, principal.id_akun, **dasar_isi)
    h._redirect(penangan, "%s?id=%s" % (RUTE_KELOMPOK, kid))


def _ubah(penangan, principal) -> None:
    tinjauan, data = _terima(penangan, principal, AKSI_UBAH)
    aksi.wajib_field(data, frozenset({"nama", "lokasi", "guru_id", "kuota"}))
    tautan = jt.periksa_tautan_meeting(data["lokasi"])
    kid = jd.periksa_kelompok_id(tinjauan["data"].get("kelompok_id"))
    guru = guru_map()
    with _buka(tulis=True) as kon:
        js.ubah_kelompok(kon, principal.id_akun, kid, nama=data["nama"], lokasi=tautan,
                         guru_id=_guru_sah(guru, data["guru_id"]), kuota=_angka(data["kuota"]),
                         sekarang=alur.waktu_sekarang())
    h._redirect(penangan, "%s?id=%s" % (RUTE_KELOMPOK, kid))


def _tempatkan(penangan, principal) -> None:
    tinjauan, data = _terima(penangan, principal, AKSI_TEMPATKAN)
    order_id = dasar.periksa_order_id(tinjauan["data"].get("order_id"))
    if set(data) == {"kelompok_id"}:
        def _simpan_mini():
            kid = jd.periksa_kelompok_id(data["kelompok_id"])
            with _buka(tulis=True) as kon:
                jadwal_mini_aksi.tempatkan_mini(kon, principal.id_akun, order_id, kelompok_id=kid,
                                                sekarang=alur.waktu_sekarang())
            h._redirect(penangan, "/admin/kelas/verifikasi?order=%s" % order_id)
        _jalankan(penangan, _simpan_mini, copy_isian=COPY_ISIAN_MINI)
        return
    if set(data) == {"guru_id", "tanggal", "jam"}:
        guru_id = _guru_sah(guru_map(), data["guru_id"])
        tanggal, jam = data["tanggal"], data["jam"]
        with _buka(tulis=True) as kon:
            js.tempatkan(kon, principal.id_akun, order_id, guru_id=guru_id,
                         tanggal=tanggal, jam=jam, sekarang=alur.waktu_sekarang())
        h._redirect(penangan, "/admin/kelas/verifikasi?order=%s" % order_id)
        return
    raise ValueError("isian penempatan tidak sah")


def _lepas(penangan, principal) -> None:
    tinjauan, data = _terima(penangan, principal, AKSI_LEPAS)
    aksi.wajib_field(data, frozenset())
    order_id = dasar.periksa_order_id(tinjauan["data"].get("order_id"))
    versi = tinjauan["data"].get("target_revisi")  # = dibuat penempatan yang dilihat admin; tanpa itu ditolak store (409)
    try:
        with _buka(tulis=True) as kon:
            jadwal_lepas.lepas(kon, principal.id_akun, order_id, versi=versi, sekarang=alur.waktu_sekarang())
    except dsr.GalatJadwalPrivate as galat:
        logging.getLogger(__name__).error("lepas penempatan ditolak: jadwal private %s", type(galat).__name__)
        return h._galat(penangan, 503, COPY_LAYANAN)
    h._redirect(penangan, "/admin/kelas/verifikasi?order=%s" % order_id)


def _pindah(penangan, principal) -> None:
    tinjauan, data = _terima(penangan, principal, AKSI_PINDAH)
    aksi.wajib_field(data, frozenset({"kelompok_id"}))
    order_id = dasar.periksa_order_id(tinjauan["data"].get("order_id"))
    asal = tinjauan["data"].get("kelompok_id")
    versi = tinjauan["data"].get("target_revisi")

    def _simpan():
        tujuan = jd.periksa_kelompok_id(data["kelompok_id"])
        with _buka(tulis=True) as kon:
            jadwal_mini_aksi.pindahkan_mini(kon, principal.id_akun, order_id, dari_kelompok_id=asal,
                                            kelompok_id=tujuan, sekarang=alur.waktu_sekarang(), versi=versi)
        h._redirect(penangan, "%s?id=%s&tab=anggota" % (RUTE_KELOMPOK, jd.periksa_kelompok_id(asal)))
    _jalankan(penangan, _simpan, copy_isian=COPY_ISIAN_PINDAH)


def _induk(tinjauan) -> tuple:
    isi = tinjauan["data"]
    if set(isi) == {"kelompok_id"}:
        return "kelompok_id", jd.periksa_kelompok_id(isi["kelompok_id"])
    if set(isi) == {"order_id"}:
        return "order_id", dasar.periksa_order_id(isi["order_id"])
    raise PermissionError("Tinjauan tidak sah.")


def _sesi_sah(kon, data, induk) -> dict:
    sesi = js.pertemuan_dari(kon, data.get("pertemuan_id"))
    if sesi is None or sesi[induk[0]] != induk[1]:
        raise jd.JadwalTidakDitemukan()
    return sesi


def _kembali_sesi(induk) -> str:
    if induk[0] == "kelompok_id":
        return "%s?id=%s" % (RUTE_KELOMPOK, induk[1])
    return "/admin/kelas/verifikasi?order=%s" % induk[1]


def _ubah_sesi(penangan, principal) -> None:
    tinjauan, data = _terima(penangan, principal, AKSI_SESI_UBAH)
    aksi.wajib_field(data, frozenset({"pertemuan_id", "tanggal", "jam"}))
    induk = _induk(tinjauan)
    with _buka(tulis=True) as kon:
        _sesi_sah(kon, data, induk)
        if induk[0] == "kelompok_id":
            jadwal_mini_aksi.ubah_pertemuan_kelompok(kon, principal.id_akun, data["pertemuan_id"],
                                                     tanggal=data["tanggal"], jam=data["jam"],
                                                     sekarang=alur.waktu_sekarang())
        else:
            js.ubah_pertemuan(kon, principal.id_akun, data["pertemuan_id"], tanggal=data["tanggal"],
                              jam=data["jam"], sekarang=alur.waktu_sekarang())
    h._redirect(penangan, _kembali_sesi(induk))


def _batal_sesi(penangan, principal) -> None:
    tinjauan, data = _terima(penangan, principal, AKSI_SESI_BATAL)
    aksi.wajib_field(data, frozenset({"pertemuan_id", "batal"}))
    if data["batal"] not in ("0", "1"):
        raise ValueError("status batal tidak sah")
    induk = _induk(tinjauan)
    with _buka(tulis=True) as kon:
        _sesi_sah(kon, data, induk)
        js.batalkan_pertemuan(kon, principal.id_akun, data["pertemuan_id"], batal=data["batal"] == "1",
                              sekarang=alur.waktu_sekarang())
    h._redirect(penangan, _kembali_sesi(induk))


def _hapus_tunggu(penangan, principal) -> None:
    """Admin menghapus satu entri antre dari daftar tunggu; id dan kelompok dari tinjauan bertanda tangan (tanpa isian lain)."""
    tinjauan, data = _terima(penangan, principal, AKSI_TUNGGU_HAPUS)
    if data:
        raise ValueError("isian hapus daftar tunggu tidak sah")
    kid = jd.periksa_kelompok_id(tinjauan["data"].get("kelompok_id"))
    jtg.hapus_admin(principal.id_akun, tinjauan["data"].get("tunggu_id"), alur.waktu_sekarang())
    h._redirect(penangan, "%s?id=%s" % (RUTE_KELOMPOK, kid))


def tangani_post(penangan, jalur) -> bool:
    fungsi = {RUTE_KELOMPOK: _buat, RUTE_KELOMPOK + "/ubah": _ubah,
              RUTE_PENEMPATAN: _tempatkan, RUTE_LEPAS: _lepas, RUTE_PINDAH: _pindah,
              RUTE_PERTEMUAN: _ubah_sesi, RUTE_PERTEMUAN_BATAL: _batal_sesi,
              RUTE_TUNGGU_HAPUS: _hapus_tunggu}.get(jalur)
    if fungsi is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _jalankan(penangan, lambda: fungsi(penangan, principal))
    return True
