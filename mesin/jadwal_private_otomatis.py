"""Penempatan Private otomatis (Fase 4 sisa mockup, keputusan Pemilik K-A 29 Nov 2026): orang tua memilih 2 hari + 1 jam
dari slot guru kosong; sistem memilih guru dan jadwal langsung terkunci. Admin hanya menangani kasus jam penuh.

- `pilihan`: semua pasangan hari (Senin..Sabtu) x jam `dsr.JAM_BOLEH` beserta status 'ada' / 'hampir' (tinggal satu
  guru) / 'penuh', dihitung dari `kapasitas` (jadwal tetap - sesi terisi - izin). Delapan pertemuan pola harus muat
  dalam masa akses; yang tidak muat tidak ditawarkan.
- `kunci`: SATU transaksi `BEGIN IMMEDIATE` di admin-control (pola `jadwal_pilih`, bukan berkas *store*): order aktif
  tanpa jadwal, tidak terhalang, rencana dalam masa akses, sesi terisi DIBACA ULANG di dalam transaksi, guru dipilih
  `kapasitas.pilih_guru` (jam kosong tersedikit), lalu penempatan + 8 pertemuan ditulis. Dua orang tua yang berebut
  slot terakhir diserialkan oleh kunci tulis SQLite: yang kedua melihat guru sudah terisi -> `JadwalPenuh`.
  Admin boleh memilih guru sendiri (`guru_id`): guru itu dihitung ulang di transaksi yang sama terhadap calon
  (`_pilih_guru_kunci`); tidak termasuk calon -> `JadwalKonflik` tanpa tulis. `calon_manual` hanya untuk tampilan.
- Gagal karena penuh: pemanggil mencatat `minta_admin` (antrean "Perlu admin", hubungi dalam 24 jam).
Blok jadwal tetap dan izin dibaca dari DB lain sebelum transaksi (berubah jarang; admin tetap bisa mengoreksi).
Pola hibrida K1 (`jadwal_private_pola`) dibekukan untuk order baru saat sakelar fitur ini hidup; data lama tetap terbaca.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import combinations
from typing import Optional, Tuple

import jadwal_dasar as jd
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_private_pola_aturan as pola
import jadwal_store as js
import kapasitas
import kapasitas_baca as kb
import kelas_dasar as kd
import pesanan_dasar as d
import schema_jadwal

STATUS_ADA = "ada"
STATUS_HAMPIR = "hampir"
STATUS_PENUH = "penuh"
JENIS_JAM_PENUH = "jam_penuh"
PELAKU_SISTEM = "sistem"
HARI_CAKUPAN = 50  # rentang baca kapasitas: tanggal mulai (<= 14 hari) + 4 pekan pertemuan, dengan cadangan
PESAN_TIDAK_ADA_ORDER = "tidak ada paket Private aktif yang belum berjadwal"
PESAN_GURU_TIDAK_KOSONG = "guru yang dipilih tidak kosong di jam itu"
PESAN_GURU_HANYA_ADMIN = "guru hanya boleh dipilih admin"
_POLA_PILIHAN = "%d-%d-%s"


@dataclass(frozen=True)
class Pilihan:
    hari_a: int
    hari_b: int
    jam: str
    status: str
    mulai: str        # tanggal WIB pertemuan pertama (YYYY-MM-DD)

    @property
    def kode(self) -> str:
        return _POLA_PILIHAN % (self.hari_a, self.hari_b, self.jam)

    @property
    def label(self) -> str:
        return pola.teks_pola(self.hari_a, self.hari_b, self.jam)


def urai_kode(kode) -> Tuple[int, int, str]:
    """'0-2-16:00' -> (0, 2, '16:00'); tidak sah = JadwalTidakSah tanpa gema isian."""
    if type(kode) is not str or len(kode) > 12:
        raise jd.JadwalTidakSah(pola.PESAN_POLA)
    bagian = kode.split("-")
    if len(bagian) != 3 or not bagian[0].isdigit() or not bagian[1].isdigit():
        raise jd.JadwalTidakSah(pola.PESAN_POLA)
    return pola.periksa_pola([int(bagian[0]), int(bagian[1])], bagian[2])


def rencana(hari_a: int, hari_b: int, jam: str, kini: str) -> Tuple[str, ...]:
    """Delapan waktu UTC baku pola, mulai dari tanggal terdekat >= 24 jam lagi (aturan sama dengan pola K1)."""
    tanggal = pola.tanggal_mulai_default(kini, hari_a, hari_b, jam)
    return pola.rencana_pertemuan(tanggal, jam, hari_a, hari_b, kini)


def _status(jumlah: int) -> str:
    if jumlah == 0:
        return STATUS_PENUH
    return STATUS_HAMPIR if jumlah == 1 else STATUS_ADA


def hitung_pilihan(peta: kapasitas.Peta, batas_akses: Optional[str], kini: str) -> Tuple[Pilihan, ...]:
    """Murni: semua pasangan hari x jam yang muat dalam masa akses, dengan status kapasitasnya."""
    hasil = []
    for hari_a, hari_b in combinations(sorted(dsr.HARI_BOLEH), 2):
        for jam in dsr.JAM_BOLEH:
            try:
                waktu = rencana(hari_a, hari_b, jam, kini)
            except jd.JadwalTidakSah:
                continue
            if batas_akses is None or waktu[-1] > batas_akses:
                continue
            calon = kapasitas.guru_kosong_semua(peta, waktu, dsr.MENIT_SESI)
            hasil.append(Pilihan(hari_a, hari_b, jam, _status(len(calon)), jd.tanggal_wib(waktu[0]).isoformat()))
    return tuple(hasil)


def _peta_di(kon, kini: str, order_id: Optional[str] = None) -> kapasitas.Peta:
    """Peta kapasitas; bila `order_id` diberi, hanya guru yang cocok dengan kelas anak order itu (`guru_kelas`)."""
    import guru_kelas
    awal = jd.tanggal_wib(kini)
    peta, _gm, _sesi = kb.baca(awal, awal + timedelta(days=HARI_CAKUPAN), kon=kon)
    if order_id is None:
        return peta
    blok = guru_kelas.saring_blok(dict(peta.blok), guru_kelas.kelas_order(kon, order_id))
    return kapasitas.Peta(blok, peta.sesi, peta.izin, {g: v for g, v in peta.versi.items() if g in blok})


def pilihan_untuk(kon_admin, akun_id, siswa_id, sekarang) -> Tuple[Optional[str], Tuple[Pilihan, ...]]:
    """(order_id, pilihan) untuk order Private aktif anak yang belum berjadwal; (None, ()) bila tidak ditawarkan.
    Anak milik akun lain -> PesananTidakDitemukan (dari `order_boleh_mengajukan`). Hanya baca."""
    kini = kd.ke_baku(sekarang)
    oid = bc.order_boleh_mengajukan(kon_admin, akun_id, siswa_id, kini)
    if oid is None:
        return None, ()
    return oid, hitung_pilihan(_peta_di(kon_admin, kini, oid), js._batas_akses_order(kon_admin, oid), kini)


def calon_manual(kon, order_id: str, kini: str) -> Tuple[Tuple[str, int], ...]:
    """Guru yang boleh dipilih admin untuk order ini (hanya baca): kosong di semua pertemuan pada minimal satu pilihan
    yang belum penuh. Pasangan (guru, menit kosong pekan ini), urut menit kosong TERBANYAK dulu (mockup; penempatan
    otomatis tetap tersedikit dulu) lalu id guru.
    Untuk tampilan saja; keputusan tetap di `_pilih_guru_kunci` pada pilihan yang benar-benar dikunci."""
    peta = _peta_di(kon, kini, order_id)
    senin = kapasitas.senin_dari(jd.tanggal_wib(kini))
    bisa = [p for p in hitung_pilihan(peta, js._batas_akses_order(kon, order_id), kini) if p.status != STATUS_PENUH]
    calon = frozenset().union(*(kapasitas.guru_kosong_semua(peta, rencana(p.hari_a, p.hari_b, p.jam, kini),
                                                           dsr.MENIT_SESI) for p in bisa))
    return tuple((g, kapasitas.sisa_menit_pekan(peta, g, senin))
                 for g in kapasitas.urut_jam_kosong_terbanyak(peta, calon, senin))


def _tulis_penempatan(kon, order_id: str, guru: str, waktu, aktor: str, kini: str) -> None:
    try:
        kon.execute(
            "INSERT INTO jadwal_penempatan(order_id,kelompok_id,guru_id,lokasi,dibuat,diubah,dibuat_oleh,diubah_oleh) "
            "VALUES(?,NULL,?,?,?,?,?,?)", (order_id, guru, schema_jadwal.LOKASI_PRIVATE, kini, kini, aktor, aktor))
        for ke, mulai in enumerate(waktu, start=1):
            kon.execute("INSERT INTO jadwal_pertemuan(kelompok_id,order_id,ke,mulai,menit,dibatalkan,diubah,diubah_oleh) "
                        "VALUES(NULL,?,?,?,?,0,?,?)", (order_id, ke, mulai, dsr.MENIT_SESI, kini, aktor))
    except sqlite3.IntegrityError as galat:
        raise js._peta_integritas(galat) from None


def _pilih_guru_kunci(peta: kapasitas.Peta, waktu: Tuple[str, ...], guru_id: Optional[str]) -> str:
    """Guru penempatan: `guru_id` kosong = sistem memilih (`pilih_guru`); diisi = harus termasuk calon untuk waktu itu.
    Calon kosong sama sekali = JadwalPenuh; guru pilihan admin yang tidak kosong = JadwalKonflik (tanpa tulis)."""
    if guru_id is None:
        guru = kapasitas.pilih_guru(peta, waktu, dsr.MENIT_SESI)
        if guru is None:
            raise jd.JadwalPenuh()
        return guru
    if guru_id not in kapasitas.guru_kosong_semua(peta, waktu, dsr.MENIT_SESI):
        raise jd.JadwalKonflik(PESAN_GURU_TIDAK_KOSONG)
    return guru_id


def kunci_order(kon_admin, order_id: str, kode_pilihan: str, sekarang, *, aktor: str = PELAKU_SISTEM,
                akun_id: Optional[str] = None, siswa_id: Optional[int] = None,
                guru_id: Optional[str] = None) -> str:
    """Kunci jadwal order Private: mengembalikan guru terpilih. Syarat gagal = galat domain tanpa tulis apa pun.

    `akun_id`/`siswa_id` diisi = jalur orang tua: order diturunkan ulang dari (akun, anak) di dalam transaksi dan harus
    sama dengan `order_id`. Kosong = jalur admin (aktor = id admin).
    `guru_id` hanya dari admin: kosong = sistem memilih; diisi = guru itu wajib kosong di semua pertemuan pilihan ini.
    """
    d.periksa_koneksi(kon_admin)
    if akun_id is not None and guru_id is not None:
        raise jd.JadwalTidakSah(PESAN_GURU_HANYA_ADMIN)
    hari_a, hari_b, jam = urai_kode(kode_pilihan)
    kini = kd.ke_baku(sekarang)
    pelaku = d.periksa_pelaku(aktor)
    with d.tulis(kon_admin):
        if akun_id is not None:
            if bc.order_boleh_mengajukan(kon_admin, akun_id, siswa_id, kini) != order_id:
                raise kd.KelasKonflik(PESAN_TIDAK_ADA_ORDER)
        fakta = bc.fakta_order(kon_admin, order_id, kini)
        if not fakta.aktif or fakta.berjadwal or fakta.terhalang:
            raise kd.KelasKonflik(PESAN_TIDAK_ADA_ORDER)
        waktu = rencana(hari_a, hari_b, jam, kini)
        js._pastikan_dalam_akses(waktu[-1], fakta.batas)
        if fakta.batas is None:
            raise jd.JadwalKonflik(js.PESAN_LEWAT_AKSES)
        guru = _pilih_guru_kunci(_peta_di(kon_admin, kini, order_id), waktu, guru_id)
        js._pensiunkan_penempatan_lama(kon_admin, order_id, kini)
        _tulis_penempatan(kon_admin, order_id, guru, waktu, pelaku, kini)
        return guru


# --- antrean "Perlu admin" (jadwal-private.db) ---------------------------------------------------

def catat_minta_admin(order_id: str, jenis: str, rincian: str, kini: str, *, path=None) -> bool:
    """Catat permintaan terbuka (idempoten: sudah ada yang terbuka untuk order+jenis = False tanpa tulis)."""
    with dsr.dengan_tulis(path, buat=True) as kon:
        ada = kon.execute("SELECT 1 FROM private_minta_admin WHERE order_id=? AND jenis=? AND ditutup IS NULL",
                          (order_id, jenis)).fetchone()
        if ada is not None:
            return False
        kon.execute("INSERT INTO private_minta_admin (order_id, jenis, rincian, dibuat) VALUES (?,?,?,?)",
                    (order_id, jenis, rincian[:120], kini))
        return True


def minta_admin_terbuka(*, path=None) -> list:
    def _f(kon):
        if not dsr.ada_tabel(kon, "private_minta_admin"):
            return []
        return [dict(b) for b in kon.execute("SELECT id, order_id, jenis, rincian, dibuat FROM private_minta_admin "
                                             "WHERE ditutup IS NULL ORDER BY dibuat, id")]
    return dsr.dengan_baca(path, _f, [])


def tutup_minta_admin(minta_id: int, *, oleh: str, kini: str, path=None) -> None:
    if type(minta_id) is not int or minta_id < 1:
        raise jd.JadwalTidakSah("permintaan tidak sah")
    with dsr.dengan_tulis(path) as kon:
        if kon.execute("SELECT 1 FROM private_minta_admin WHERE id=? AND ditutup IS NULL", (minta_id,)).fetchone() is None:
            raise jd.JadwalTidakDitemukan()
        kon.execute("UPDATE private_minta_admin SET ditutup=?, ditutup_oleh=? WHERE id=?", (kini, oleh, minta_id))


def tutup_minta_order(order_id: str, *, oleh: str, kini: str, path=None) -> None:
    """Tutup semua permintaan terbuka order ini (dipakai setelah jadwal berhasil dikunci). Berkas belum ada = no-op."""
    try:
        with dsr.dengan_tulis(path) as kon:
            if not dsr.ada_tabel(kon, "private_minta_admin"):
                return
            kon.execute("UPDATE private_minta_admin SET ditutup=?, ditutup_oleh=? WHERE order_id=? AND ditutup IS NULL",
                        (kini, oleh, order_id))
    except jd.JadwalTidakDitemukan:
        return
