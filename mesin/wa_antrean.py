"""Antrean "Pesan WhatsApp" admin (Fase 3, P2 semi-otomatis): momen DITURUNKAN dari data yang sudah ada.

Empat momen, masing-masing dengan kunci tetap supaya penanda terkirim (`wa_tanda`) idempoten:
- `daftar:<siswa>`    anak terdaftar lewat pendaftaran akun anak (persetujuan_daftar_anak) dalam JENDELA_HARI;
- `catatan:<id>`      catatan les TERKIRIM terbaru per anak dalam JENDELA_HARI (guru-catatan.db; draf tidak dibaca);
- `tagihan:<order>`   order paket kelas berstatus belum dibayar (belum kedaluwarsa);
- `paket:<order>`     paket lunas yang pertemuan terakhirnya berakhir dalam JENDELA_HARI (detektor `lencana_les`);
- `bukti:<order>:<setuju|tolak>`  keputusan admin atas bukti transfer paket kelas dalam JENDELA_HARI (dari
  `kelas_verifikasi`; bukti yang belum diputuskan tidak punya momen).
- `tawar_jam:<id>`  tawaran jam Private yang masih berlaku (`jadwal_private_tawaran`, F2).
- `guru_baru:<siswa>_<id>`  ganti guru permanen admin untuk Private: satu momen per anak per batch (`_momen_guru_baru`).
Tidak ada pengiriman dari server: admin membuka wa.me lalu menandai terkirim. Nomor hanya dari `kontak_akun` (orang
tua pembayar, per akun anak) dan hanya dirender di halaman admin. Tautan orang tua dibentuk ulang dari handle
tersimpan (`tautan_ortu_dasar.tautan_aktif`) dan TIDAK PERNAH dibuat/diputar dari antrean; anak tanpa tautan aktif
ditandai "buat tautan dulu". Templat bawaan = draf; admin bisa menggantinya (`wa_templat`). Tanpa skor/diagnosis anak.
"""
from __future__ import annotations

import logging
import sqlite3
import urllib.parse
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import brand
import guru_catatan_dasar as catatan
import guru_pertemuan_ortu as ortu
import kelas_dasar as kd
import kelas_status as ks
import kontak_akun
import lencana_les
import students
import tautan_ortu_dasar as tautan
import tautan_ortu_token as tok
import wa_tanda
import wa_templat

_log = logging.getLogger(__name__)
JENDELA_HARI = 14
FORMAT = "%Y-%m-%dT%H:%M:%S"
DAFTAR, CATATAN, TAGIHAN, PAKET = "daftar", "catatan", "tagihan", "paket"
GANTI, ULANG, TENGGAT = "ganti", "ulang", "tenggat"
BUKTI_SETUJU, BUKTI_TOLAK = "bukti_setuju", "bukti_tolak"
GURU_BARU = "guru_baru"  # ganti guru permanen admin untuk Private (satu momen per anak per batch, _momen_guru_baru)
KELOMPOK = "kelompok"  # penempatan Mini oleh ADMIN (pindah/tempatkan) dalam jendela; pilihan orang tua tidak punya momen
KURSI = "kursi"  # tawaran kursi Mini ke urutan daftar tunggu (T4c-2): teks TEMPLAT + keterangan kelompok
TAWAR_JAM = "tawar_jam"  # tawaran jam Private (F2): teks dibentuk `jadwal_private_tawaran_antrean`, bukan TEMPLAT
LABEL = {DAFTAR: "Anak terdaftar", CATATAN: "Catatan les baru", TAGIHAN: "Tagihan terbit", PAKET: "Paket selesai",
         GANTI: "Guru pengganti", ULANG: "Jadwal ulang", TENGGAT: "Tenggat tugas lewat",
         BUKTI_SETUJU: "Bukti transfer disetujui", BUKTI_TOLAK: "Bukti perlu diunggah ulang",
         TAWAR_JAM: "Tawaran jam", KURSI: "Kursi kosong ditawarkan",
         GURU_BARU: "Guru baru (ganti permanen)", KELOMPOK: "Kelompok Mini baru"}
# Templat BAWAAN (draf, bisa diganti admin di /admin/kelas/pesan-wa lewat `wa_templat`).
TEMPLAT = {
    DAFTAR: ("Halo Ayah/Bunda {nama}, terima kasih sudah mendaftar di Jagomat. Perkembangan belajar {nama} bisa "
             "dilihat kapan saja lewat tautan pribadi ini: {url} . Simpan tautannya dan jangan dibagikan, ya."),
    CATATAN: "Halo Ayah/Bunda {nama}, catatan les pertemuan {ke} dari guru sudah ada. Silakan dibaca di sini: {url}",
    TAGIHAN: ("Halo Ayah/Bunda {nama}, tagihan paket belajar {nama} sudah terbit. Rincian dan cara bayarnya ada di "
              "halaman orang tua: {url}"),
    PAKET: ("Halo Ayah/Bunda {nama}, paket les {nama} sudah selesai. Terima kasih sudah belajar bersama Jagomat! "
            "Ringkasan paket dan langkah berikutnya ada di sini: {url}"),
    GANTI: ("Halo Ayah/Bunda {nama}, guru les pertemuan ke-{ke} berhalangan hadir. Les tetap berjalan di jam yang sama "
            "bersama guru pengganti dari Jagomat. Jadwal lengkap ada di sini: {url}"),
    ULANG: ("Halo Ayah/Bunda {nama}, guru les pertemuan ke-{ke} berhalangan hadir. Kami ingin mengatur jadwal pengganti: "
            "mohon balas pesan ini dengan hari dan jam yang cocok. Jadwal lengkap ada di sini: {url}"),
    TENGGAT: ("Halo Ayah/Bunda {nama}, tenggat tugas pertemuan ke-{ke} sudah lewat dan tugasnya belum dikirim. "
              "Anak masih bisa mengerjakannya; lihat di halaman orang tua: {url}"),
    BUKTI_SETUJU: ("Halo Ayah/Bunda {nama}, bukti transfer paket belajar {nama} sudah kami terima dan paketnya aktif. "
                   "Jadwal dan catatan les ada di halaman orang tua: {url}"),
    BUKTI_TOLAK: ("Halo Ayah/Bunda {nama}, bukti transfer paket belajar {nama} belum bisa kami terima. Silakan unggah "
                  "ulang bukti yang benar lewat halaman orang tua: {url}"),
    GURU_BARU: ("Halo Ayah/Bunda {nama}, mulai pertemuan berikutnya les {nama} akan dibimbing guru baru dari Jagomat. "
                "Jadwal lengkap ada di sini: {url}"),
    KELOMPOK: ("Halo Ayah/Bunda {nama}, mulai sekarang {nama} belajar di kelompok Mini Class. Sisa pertemuan ikut pindah. "
               "Jadwal lengkapnya ada di halaman orang tua: {url}"),
    KURSI: ("Halo Ayah/Bunda {nama}, ada kursi kosong di kelompok Mini Class. Kalau masih berminat, silakan balas "
            "pesan ini. Jadwal kelompok ada di sini: {url}"),
}


# Jangkar di halaman orang tua per momen: tagihan dan bukti ditolak langsung membuka kartu tagihan
# (`kelas_pages.kartu_tagihan`, id `ortu-tagihan-banner`); keputusan Pemilik K3 1 Des 2026 = tagihan hanya di halaman orang tua.
JANGKAR = {TAGIHAN: "#ortu-tagihan-banner", BUKTI_TOLAK: "#ortu-tagihan-banner"}


def jendela_hari() -> int:
    """Jendela antrean (hari) dari Pengaturan les admin; bawaan JENDELA_HARI."""
    import pengaturan_les
    return int(pengaturan_les.nilai("jendela_wa_hari"))


def _batas(kini: str) -> str:
    return (datetime.strptime(kini, FORMAT) - timedelta(days=jendela_hari())).strftime(FORMAT)


def _akun_anak(kon_belajar, siswa_id: int) -> Optional[str]:
    """id akun murid aktif milik anak ini (pemegang kontak orang tua), atau None."""
    return students.id_akun_murid_banyak(kon_belajar, [int(siswa_id)]).get(int(siswa_id))


def _momen_daftar(kon_belajar, kini: str) -> List[dict]:
    if kon_belajar.execute("SELECT 1 FROM sqlite_master WHERE name='persetujuan_daftar_anak'").fetchone() is None:
        return []
    return [{"kunci": f"{DAFTAR}:{int(b[0])}", "momen": DAFTAR, "siswa_id": int(b[0]), "akun": None, "waktu": b[1]}
            for b in kon_belajar.execute("SELECT siswa_id, setuju_pada FROM persetujuan_daftar_anak "
                                         "WHERE setuju_pada >= ? AND setuju_pada <= ?", (_batas(kini), kini))]


_SQL_CATATAN = ("SELECT c.id, c.siswa_id, c.pertemuan_ke, c.dibuat FROM catatan_sesi c JOIN "
                "(SELECT MAX(id) AS m FROM catatan_sesi WHERE status='terkirim' AND dibuat >= ? GROUP BY siswa_id) x "
                "ON x.m = c.id")


def _momen_catatan(kini: str) -> List[dict]:
    def baca(kon):
        if not catatan.ada_tabel(kon, "catatan_sesi"):
            return []
        return kon.execute(_SQL_CATATAN, (_batas(kini),)).fetchall()
    return [{"kunci": f"{CATATAN}:{int(i)}", "momen": CATATAN, "siswa_id": int(s), "akun": None, "waktu": dibuat,
             "ke": ke} for i, s, ke, dibuat in catatan.baca(baca, [])]


_SQL_TENGGAT = ("SELECT sesi_id, siswa_id, pertemuan_ke, tenggat, pertemuan_ref FROM tugas_pertemuan "
                "WHERE tenggat IS NOT NULL AND tenggat < ?")


def _momen_tenggat(kon_belajar, kini: str, kon_jadwal=None) -> List[dict]:
    """Tugas Mini dan Private yang tenggatnya sudah lewat dan sesinya belum dikirim (satu momen per sesi/anak)."""
    def baca(kon):
        if not catatan.ada_tabel(kon, "tugas_pertemuan"):
            return []
        return kon.execute(_SQL_TENGGAT, (kini,)).fetchall()
    hasil = []
    for sesi_id, siswa_id, ke, tenggat, ref in catatan.baca(baca, []):
        belum = kon_belajar.execute("SELECT 1 FROM sesi WHERE id=? AND siswa_id=? AND selesai IS NULL "
                                    "AND dibatalkan IS NULL", (int(sesi_id), int(siswa_id))).fetchone()
        if belum is not None:
            hasil.append({"kunci": f"{TENGGAT}:{int(sesi_id)}:{int(siswa_id)}", "momen": TENGGAT,
                          "siswa_id": int(siswa_id), "akun": None, "waktu": tenggat, "ke": int(ke),
                          **_tambahan_kelompok(_nama_kelompok_ref(kon_jadwal, ref))})
    return hasil


def _nama_kelompok_ref(kon_jadwal, pertemuan_ref) -> Optional[str]:
    """Nama kelompok Mini bila `pertemuan_ref` (`klp_...:<ke>`) milik kelompok; Private (`kor_...`) = None."""
    kelompok_id = str(pertemuan_ref).split(":", 1)[0]
    if kon_jadwal is None or not kelompok_id.startswith("klp_"):
        return None
    baris = kon_jadwal.execute("SELECT nama FROM jadwal_kelompok WHERE id=?", (kelompok_id,)).fetchone()
    return None if baris is None else baris[0]


def _order_kini(kon_jadwal, kini: str):
    return kon_jadwal.execute("SELECT %s FROM kelas_order WHERE dibuat >= ? ORDER BY rowid DESC" % ks.KOLOM_ORDER,
                              ((datetime.strptime(kini, FORMAT) - timedelta(days=120)).strftime(FORMAT),)).fetchall()


def _paket_selesai_baru(kon_jadwal, order, kini: str) -> Optional[str]:
    """Waktu mulai pertemuan terakhir bila paket order ini selesai dan berakhir dalam jendela, selain itu None."""
    penempatan = ortu._penempatan_order(kon_jadwal, order["id"])
    if penempatan is None:
        return None
    titik = [{"ke": int(b["ke"]), "mulai": b["mulai"], "menit": int(b["menit"]), "sudah_mulai": b["mulai"] <= kini,
              "hadir": None, "topik": None} for b in ortu._pertemuan_semua(kon_jadwal, penempatan)]
    if not lencana_les.paket_selesai(titik, kini):
        return None
    akhir = max(t["mulai"] for t in titik)
    return akhir if akhir >= _batas(kini) else None


def _momen_order(kon_jadwal, kini: str) -> List[dict]:
    hasil = []
    for order in _order_kini(kon_jadwal, kini):
        status = ks.status_dari(order, ks.fakta_order(kon_jadwal, order["id"]), kini)
        dasar = {"siswa_id": int(order["siswa_id"]), "akun": order["akun_id"]}
        if status == kd.STATUS_BELUM_BAYAR:
            hasil.append({"kunci": f"{TAGIHAN}:{order['id']}", "momen": TAGIHAN, "waktu": order["dibuat"], **dasar})
        elif status == kd.STATUS_AKTIF:
            akhir = _paket_selesai_baru(kon_jadwal, order, kini)
            if akhir is not None:
                hasil.append({"kunci": f"{PAKET}:{order['id']}", "momen": PAKET, "waktu": akhir, **dasar})
    return hasil


_SQL_BUKTI = ("SELECT v.order_id, v.keputusan, v.dibuat, o.siswa_id, o.akun_id FROM kelas_verifikasi v "
              "JOIN kelas_order o ON o.id=v.order_id WHERE v.dibuat >= ? AND v.dibuat <= ? ORDER BY v.id")


def _momen_bukti(kon_jadwal, kini: str) -> List[dict]:
    """Keputusan admin atas bukti transfer paket kelas dalam jendela: satu momen per (order, keputusan).

    Hanya baris `kelas_verifikasi` (bukti yang belum diputuskan tidak punya baris). Kunci tetap
    `bukti:<order>:<setuju|tolak>` supaya penanda terkirim idempoten; tanpa nama anak di kunci.
    """
    hasil = []
    for order_id, keputusan, dibuat, siswa_id, akun_id in kon_jadwal.execute(_SQL_BUKTI, (_batas(kini), kini)).fetchall():
        momen = BUKTI_SETUJU if keputusan == "setuju" else BUKTI_TOLAK
        hasil.append({"kunci": f"bukti:{order_id}:{keputusan}", "momen": momen, "siswa_id": int(siswa_id),
                      "akun": akun_id, "waktu": dibuat})
    return hasil


_SQL_ANAK_SESI = (    "SELECT o.siswa_id, o.akun_id, s.ke, NULL FROM jadwal_pertemuan s JOIN kelas_order o ON o.id = s.order_id WHERE s.id = ? "
    "UNION ALL SELECT o.siswa_id, o.akun_id, s.ke, k.nama FROM jadwal_pertemuan s JOIN jadwal_kelompok k ON k.id = s.kelompok_id "
    "JOIN jadwal_penempatan p ON p.kelompok_id = s.kelompok_id JOIN kelas_order o ON o.id = p.order_id WHERE s.id = ?"
)


def _momen_cara(kon_jadwal, pertemuan_id: int, info: dict, ganti_guru: dict) -> Optional[str]:
    """Momen untuk penanganan terbaru satu pertemuan; None = tidak ada pesan ke orang tua.

    Daftar putih per cara: 'pengganti' (izin guru) = Guru pengganti, kecuali penggantinya pemegang sesi sebelum
    baris ini (guru ganti-guru terakhir bila ada, selain itu guru asal; terjadi saat tawaran dibatalkan dan sesi dikembalikan); 'jadwal_ulang' = Jadwal ulang. 'ganti_guru' (admin memindahkan murid permanen) bukan
    guru berhalangan, jadi tanpa momen di sini (momen guru baru tersendiri: `_momen_guru_baru`); cara lain/baru juga tanpa momen sampai punya maksud dan templat sendiri.
    """
    import guru_izin
    import guru_pengganti
    if info["cara"] == guru_izin.CARA_JADWAL_ULANG:
        return ULANG
    if info["cara"] != guru_izin.CARA_PENGGANTI:
        return None
    pemegang = ganti_guru[pertemuan_id][1] if pertemuan_id in ganti_guru else guru_pengganti.guru_asal(kon_jadwal, pertemuan_id)
    return None if info["guru_id"] == pemegang else GANTI


def _momen_izin(kon_jadwal, kini: str) -> List[dict]:
    """Pertemuan terdampak izin guru yang ditangani admin dalam jendela (pengganti / jadwal ulang), satu momen per anak."""
    import guru_izin
    import guru_izin_aturan
    import jadwal_private_dasar as dsr
    if not guru_izin_aturan.aktif():
        return []
    try:
        tangan = guru_izin.penanganan()
        ganti_guru = guru_izin.ganti_guru_terbaru()
    except (dsr.GalatJadwalPrivate, OSError):
        return []
    batas = _batas(kini)
    hasil = []
    for pid, info in tangan.items():
        if info["dibuat"] < batas:
            continue
        momen = _momen_cara(kon_jadwal, pid, info, ganti_guru)
        if momen is None:
            continue
        for siswa_id, akun_id, ke, kelompok in kon_jadwal.execute(_SQL_ANAK_SESI, (pid, pid)).fetchall():
            hasil.append({"kunci": "%s:%d_%d" % (momen, pid, int(siswa_id)), "momen": momen, "siswa_id": int(siswa_id),
                          "akun": akun_id, "waktu": info["dibuat"], "ke": int(ke),
                          **_tambahan_kelompok(kelompok)})
    return hasil


def _tambahan_kelompok(nama) -> dict:
    """Sufiks nama kelompok Mini (keputusan Pemilik 7 Des 2026); Private (nama None) tanpa sufiks."""
    return {"tambahan": KELOMPOK_TAMBAHAN % nama} if nama else {}

_SQL_KELOMPOK = ("SELECT o.id, o.siswa_id, o.akun_id, p.kelompok_id, k.nama, p.dibuat FROM jadwal_penempatan p "
                 "JOIN kelas_order o ON o.id = p.order_id JOIN jadwal_kelompok k ON k.id = p.kelompok_id "
                 "WHERE p.kelompok_id IS NOT NULL AND p.dibuat >= ? AND p.dibuat_oleh IS NOT o.akun_id")


def _digit_waktu(waktu: str) -> str:
    """'2026-12-08T16:10:00' → '20261208161000' (maks 20 digit, cocok pola kunci wa_tanda)."""
    return "".join(ch for ch in str(waktu) if ch.isdigit())[:20] or "0"


def _momen_kelompok(kon_jadwal, kini: str) -> List[dict]:
    """Penempatan Mini yang DIBUAT ADMIN (pindah atau tempatkan) dalam jendela; pilihan orang tua tidak punya momen.

    `dibuat_oleh` penempatan = akun admin bila admin yang menempatkan, dan = akun pemesan bila orang tua memilih sendiri
    (jadwal_pilih). Pindah menulis ulang baris penempatan (DELETE + INSERT), jadi `dibuat` = waktu pindah.
    Kunci `kelompok:<siswa>_<digit waktu dibuat>` (pendek: kolom `wa_terkirim.kunci` maks 60) = satu momen per penempatan;
    rowid tidak dipakai karena SQLite memakai ulang rowid setelah DELETE.
    """
    baris = kon_jadwal.execute(_SQL_KELOMPOK, (_batas(kini),)).fetchall()
    return [{"kunci": f"{KELOMPOK}:{int(b[1])}_{_digit_waktu(b[5])}", "momen": KELOMPOK, "siswa_id": int(b[1]), "akun": b[2],
             "waktu": b[5], **_tambahan_kelompok(b[4])} for b in baris]


_SQL_ORDER_PERTEMUAN = ("SELECT o.id, o.siswa_id, o.akun_id FROM jadwal_pertemuan p JOIN kelas_order o ON o.id = p.order_id "
                        "WHERE p.id = ?")


def _momen_guru_baru(kon_jadwal, kini: str) -> List[dict]:
    """Ganti guru permanen (admin, cara ganti_guru) untuk Private: SATU momen per anak per batch, dalam jendela.

    Batch = baris `sesi_pengganti` dengan `dibuat` sama pada satu order (satu baris per pertemuan mendatang). Kunci
    memakai id baris terkecil batch (tabel append-only), jadi tidak bergantung pada sakelar izin atau baris izin/jadwal
    ulang yang lebih baru. Hanya membaca; nama guru diambil dari akun guru batch itu, bukan guru order saat ini.
    """
    import guru_izin
    import jadwal_private_dasar as dsr
    try:
        baris = guru_izin.ganti_guru_sejak(_batas(kini))
    except (dsr.GalatJadwalPrivate, OSError, sqlite3.Error) as galat:
        _log.warning("ganti guru tidak terbaca: %s", type(galat).__name__)
        return []
    return _momen_per_batch(kon_jadwal, baris)


def _momen_per_batch(kon_jadwal, baris) -> List[dict]:
    """Satu momen per (order, dibuat). `baris` urut id naik, jadi baris pertama tiap batch memuat id terkecil."""
    hasil, sudah = [], set()
    for baris_id, pertemuan_id, guru_id, dibuat in baris:
        order = kon_jadwal.execute(_SQL_ORDER_PERTEMUAN, (pertemuan_id,)).fetchone()
        if order is None or (order[0], dibuat) in sudah:
            continue
        sudah.add((order[0], dibuat))
        hasil.append({"kunci": "%s:%d_%d" % (GURU_BARU, int(order[1]), baris_id), "momen": GURU_BARU,
                      "siswa_id": int(order[1]), "akun": order[2], "waktu": dibuat, **_tambahan_guru_baru(guru_id)})
    return hasil


def _tambahan_guru_baru(guru_id) -> dict:
    """Sufiks nama guru baru (nama login guru yang masih aktif). Tanpa nama = tanpa sufiks; id tidak pernah tampil."""
    import jadwal_anak_kartu
    nama = jadwal_anak_kartu.nama_guru(guru_id)
    return {"tambahan": GURU_BARU_TAMBAHAN % nama} if nama else {}


AWALAN_KUNCI = {DAFTAR: DAFTAR, CATATAN: CATATAN, TAGIHAN: TAGIHAN, PAKET: PAKET,
                 GANTI: GANTI, ULANG: ULANG, TENGGAT: TENGGAT, TAWAR_JAM: TAWAR_JAM, KURSI: KURSI,
                 GURU_BARU: GURU_BARU, KELOMPOK: KELOMPOK}


def momen_dari_kunci(kunci: str) -> Optional[str]:
    """Momen (kunci `LABEL`) dari kunci penanda terkirim; bentuk tak dikenal = None."""
    if not isinstance(kunci, str):
        return None
    bagian = kunci.split(":")
    if not bagian:
        return None
    if bagian[0] == "bukti":
        return BUKTI_SETUJU if bagian[-1] == "setuju" else BUKTI_TOLAK
    return AWALAN_KUNCI.get(bagian[0])


def _url_tautan(siswa_id: int) -> Optional[str]:
    try:
        token = tautan.tautan_aktif(siswa_id)
    except (tok.KunciTidakAda, sqlite3.Error, OSError, ValueError):
        return None
    return None if token is None else f"{brand.URL_SITUS}/ortu/{token}"


def tautan_wa(nomor: str, teks: str) -> str:
    """https://wa.me/<angka>?text=... ; nomor dinormalkan ke angka saja (kontak_akun sudah 628...)."""
    angka = "".join(c for c in nomor if c.isdigit())
    return f"https://wa.me/{angka}?text={urllib.parse.quote(teks, safe='')}"


def _lengkapi(kon_belajar, item: dict, templat: Dict[str, str]) -> Optional[dict]:
    baris = kon_belajar.execute("SELECT nama FROM siswa WHERE id=?", (item["siswa_id"],)).fetchone()
    if baris is None:
        return None
    akun = item["akun"] or _akun_anak(kon_belajar, item["siswa_id"])
    kontak = None
    if akun:
        try:
            kontak = kontak_akun.ambil(kon_belajar, akun)
        except ValueError:
            kontak = None
    url = _url_tautan(item["siswa_id"])
    teks = None
    if url is not None:
        url_pesan = url + JANGKAR.get(item["momen"], "")
        penanda = {"nama": baris["nama"], "url": url_pesan, "ke": item.get("ke") or ""}
        teks = wa_templat.isi(templat[item["momen"]], penanda) + item.get("tambahan", "")
    wa = kontak["wa"] if kontak else None
    return {**item, "nama": baris["nama"], "wa": wa, "url": url, "teks": teks,
            "tautan_wa": tautan_wa(wa, teks) if wa and teks else None}


def _momen_tawaran(kon_belajar, kon_jadwal, kini: str) -> List[dict]:
    """Tawaran jam Private yang masih berlaku (F2). Galat baca berkas Private = tanpa momen; hanya tipenya dicatat."""
    import jadwal_private_dasar as dsr
    import jadwal_private_tawaran_antrean as jta
    try:
        return jta.momen(kon_belajar, kon_jadwal, kini)
    except (dsr.GalatJadwalPrivate, OSError, sqlite3.Error) as galat:
        _log.warning("tawaran jam tidak terbaca: %s", type(galat).__name__)
        return []


GURU_BARU_TAMBAHAN = " Nama guru baru: %s."
KELOMPOK_TAMBAHAN = " Nama kelompok: %s."
KURSI_TAMBAHAN = " Nama kelompok: %s. Balas dalam %d jam sejak pesan ini dikirim."


def _kunci_kursi(tunggu_id) -> str:
    return f"{KURSI}:{int(tunggu_id)}"


def _order_kursi(kon_jadwal, order_id: str, kini: str):
    """Baris order bila masih aktif (boleh ditawari kursi), selain itu None."""
    baris = ks.baris_order(kon_jadwal, order_id)
    if baris is None or ks.status_dari(baris, ks.fakta_order(kon_jadwal, order_id), kini) != kd.STATUS_AKTIF:
        return None
    return baris


def _waktu_tandai(kon_belajar, kuncis) -> Dict[str, str]:
    """Waktu tandai terkirim per kunci, baca saja (tabel penanda belum ada = kosong)."""
    daftar = list(kuncis)
    if not daftar or not wa_tanda.ada(kon_belajar):
        return {}
    tanda = ",".join("?" for _ in daftar)
    return {b[0]: b[1] for b in kon_belajar.execute(
        "SELECT kunci, ditandai FROM %s WHERE kunci IN (%s)" % (wa_tanda.TABEL, tanda), daftar)}


def _item_kursi(baris, entri, tambahan: str) -> dict:
    return {"kunci": _kunci_kursi(entri.tunggu_id), "momen": KURSI, "siswa_id": int(baris["siswa_id"]),
            "akun": baris["akun_id"], "waktu": entri.dibuat, "tambahan": tambahan}


def _momen_kelompok_kursi(kon_jadwal, kini: str, grup, ditandai: Dict[str, str]) -> List[dict]:
    import jadwal_tunggu_mini as jtg
    orders = {e.tunggu_id: _order_kursi(kon_jadwal, e.order_id, kini) for e in grup.antre}
    aktif = [e for e in grup.antre if orders[e.tunggu_id] is not None]
    pasangan = [(e.tunggu_id, ditandai.get(_kunci_kursi(e.tunggu_id))) for e in aktif]
    terbit = set(jtg.tawaran_terbit(pasangan, grup.sisa, kini))
    tambahan = KURSI_TAMBAHAN % (grup.nama, jtg.BATAS_TAWARAN_JAM)
    return [_item_kursi(orders[e.tunggu_id], e, tambahan) for e in aktif if e.tunggu_id in terbit]


def _momen_kursi(kon_belajar, kon_jadwal, kini: str) -> List[dict]:
    """Tawaran kursi Mini: satu momen per urutan yang boleh ditawari sekarang (kursi kosong nyata). Hanya baca.

    Galat baca berkas Private = tanpa momen; hanya tipenya yang dicatat (pola `_momen_tawaran`).
    """
    import jadwal_private_dasar as dsr
    import jadwal_tunggu_mini as jtg
    try:
        kelompok = jtg.kelompok_berkursi(kon_jadwal, kini)
        ditandai = _waktu_tandai(kon_belajar, [_kunci_kursi(e.tunggu_id) for g in kelompok for e in g.antre])
        return [item for grup in kelompok for item in _momen_kelompok_kursi(kon_jadwal, kini, grup, ditandai)]
    except (dsr.GalatJadwalPrivate, OSError, sqlite3.Error, ValueError) as galat:
        # Satu momen yang rusak tidak boleh mematahkan seluruh antrean WA (momen lain tetap tampil).
        _log.warning("kursi Mini tidak terbaca: %s", type(galat).__name__)
        return []


def keadaan_kursi(kon_belajar, tunggu_ids, kini: str) -> Dict[int, tuple]:
    """Status tawaran kursi per entri antre untuk halaman kelompok: {tunggu_id: (keadaan, ditandai, batas)}. Baca saja."""
    import jadwal_tunggu_mini as jtg
    ids = [int(t) for t in tunggu_ids]
    tanda = _waktu_tandai(kon_belajar, [_kunci_kursi(t) for t in ids])
    hasil = {}
    for tid in ids:
        ditandai = tanda.get(_kunci_kursi(tid))
        batas = jtg.batas_tawaran(ditandai) if ditandai else None
        hasil[tid] = (jtg.keadaan_tawaran(ditandai, kini), ditandai, batas)
    return hasil


def antrean(kon_belajar, kon_jadwal, kini: str) -> List[dict]:
    """Momen yang BELUM ditandai terkirim, terbaru dulu. Hanya membaca; tidak membuat tautan atau tabel."""
    mentah = _momen_daftar(kon_belajar, kini) + _momen_catatan(kini) + _momen_tenggat(kon_belajar, kini, kon_jadwal)
    tawaran = []
    if kon_jadwal is not None:
        mentah += (_momen_order(kon_jadwal, kini) + _momen_bukti(kon_jadwal, kini) + _momen_izin(kon_jadwal, kini)
                   + _momen_kursi(kon_belajar, kon_jadwal, kini) + _momen_guru_baru(kon_jadwal, kini)
                   + _momen_kelompok(kon_jadwal, kini))
        tawaran = _momen_tawaran(kon_belajar, kon_jadwal, kini)
    sudah = wa_tanda.sudah(kon_belajar, [m["kunci"] for m in mentah + tawaran])
    templat = wa_templat.berlaku(kon_belajar, TEMPLAT)
    hasil = [x for x in (_lengkapi(kon_belajar, m, templat) for m in mentah if m["kunci"] not in sudah) if x is not None]
    hasil += [t for t in tawaran if t["kunci"] not in sudah]
    return sorted(hasil, key=lambda x: x["waktu"] or "", reverse=True)


def siswa_untuk_kunci(kon_belajar, kon_jadwal, kini: str, kunci: str) -> Optional[int]:
    """Anak pemilik momen `kunci` yang MASIH ada di antrean sekarang (dihitung ulang server), atau None."""
    for item in antrean(kon_belajar, kon_jadwal, kini):
        if item["kunci"] == kunci:
            return item["siswa_id"]
    return None


# Alias publik untuk pemakai di luar modul ini (tawaran jam Private); isi tetap satu sumber.
akun_anak = _akun_anak
url_tautan = _url_tautan
