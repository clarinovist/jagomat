"""Penyimpanan lembaga les: keanggotaan, ringkasan agregat, dan pindah anak.

Seluruh SQL lembaga ada di sini. Pemilik les tidak memperoleh akses ke halaman
sesi/anak guru anggota (helper kepemilikan di ``student_profile_store`` tidak
disentuh); ia hanya melihat agregat dan boleh memindahkan anak antar guru
lembaganya. ``pindahkan`` dipanggil caller yang sudah membuka ``BEGIN IMMEDIATE``
dan memeriksa ulang SEMUA predikat di dalamnya; penolakan tidak menulis apa pun.
"""
from __future__ import annotations

from dataclasses import dataclass
import sqlite3
from typing import Dict, Iterable, Optional, Tuple

STATUS_OK = "ok"
STATUS_TIDAK_BERWENANG = "tidak_berwenang"
STATUS_SAMA = "sama"
STATUS_BENTROK_NAMA = "bentrok_nama"
STATUS_SESI_BERJALAN = "sesi_berjalan"
STATUS_PENOLAKAN_BISNIS = frozenset((STATUS_SAMA, STATUS_BENTROK_NAMA, STATUS_SESI_BERJALAN))
STATUS_TERLALU_BANYAK = "terlalu_banyak"
# Penolakan bisnis pindah banyak: semua penolakan pindah satu anak + batas jumlah per permintaan.
STATUS_PENOLAKAN_BANYAK = STATUS_PENOLAKAN_BISNIS | {STATUS_TERLALU_BANYAK}
# Batas jumlah anak dalam SATU permintaan pindah banyak (transaksi dan form tetap kecil).
BATAS_PINDAH_BANYAK = 50

# Operasi baca foto yang belum final; `unknown` ikut ditahan (pilihan restriktif).
_STATUS_FOTO_BELUM_FINAL = ("reserved", "sent", "unknown")
BATAS_NAMA = 80
# Pembeda nama kembar: "nama", "nama (2)", ... "nama (99)"; lewat itu pemanggil menolak.
BATAS_PEMBEDA = 99


class PenolakanLembaga(ValueError):
    """Perubahan keanggotaan/pembuatan lembaga melanggar aturan."""


class PenolakanNamaAnak(PenolakanLembaga):
    """Pembeda nama anak habis di pemilik lembaga; tidak ada yang ditulis."""


@dataclass(frozen=True)
class HasilPindah:
    status: str
    dari: str = ""
    nama_baru: str = ""

    @property
    def berhasil(self) -> bool:
        return self.status == STATUS_OK


@dataclass(frozen=True)
class HasilPindahBanyak:
    """Hasil pindah banyak: `jumlah` = anak yang dipindah (status ok) atau anak yang
    bermasalah (penolakan bisnis); `ke` = guru tujuan."""
    status: str
    jumlah: int = 0
    ke: str = ""

    @property
    def berhasil(self) -> bool:
        return self.status == STATUS_OK


@dataclass(frozen=True)
class AnakRingkas:
    siswa_id: int
    nama: str
    jumlah_sesi: int
    sesi_terakhir: str
    menunggu_konfirmasi: int


@dataclass(frozen=True)
class GuruRingkas:
    guru: str
    anak: Tuple[AnakRingkas, ...]
    aktif: bool = True          # False = akun guru dinonaktifkan: anaknya tetap tampil, tapi bukan tujuan pindah


def lembaga_milik(kon: sqlite3.Connection, pengguna: str):
    """Baris lembaga yang dimiliki ``pengguna``, atau None."""
    if not pengguna:
        return None
    return kon.execute(
        "SELECT id, nama, pemilik FROM lembaga WHERE pemilik = ?", (pengguna,)
    ).fetchone()


def lembaga_dari_anggota(kon: sqlite3.Connection, guru: str):
    """Baris lembaga tempat ``guru`` menjadi anggota, atau None."""
    if not guru:
        return None
    return kon.execute(
        "SELECT l.id, l.nama, l.pemilik FROM anggota_lembaga a "
        "JOIN lembaga l ON l.id = a.lembaga_id WHERE a.guru = ?", (guru,)
    ).fetchone()


def tanggal_anggota(kon: sqlite3.Connection) -> Dict[str, str]:
    """Waktu bergabung (`dibuat`, WIB naif) per guru anggota; baca saja. Satu guru hanya di satu lembaga."""
    return {guru: dibuat for guru, dibuat in kon.execute("SELECT guru, dibuat FROM anggota_lembaga")}


def anggota(kon: sqlite3.Connection, lembaga_id: int) -> Tuple[str, ...]:
    """Nama guru anggota (tanpa pemilik), urut abjad."""
    return tuple(r[0] for r in kon.execute(
        "SELECT guru FROM anggota_lembaga WHERE lembaga_id = ? ORDER BY guru",
        (lembaga_id,),
    ))


def _bersih_nama(guru: str) -> str:
    if not isinstance(guru, str) or not guru.strip() or guru != guru.strip():
        raise PenolakanLembaga("nama guru tidak sah")
    return guru


def _sudah_terikat(kon: sqlite3.Connection, guru: str) -> bool:
    return lembaga_milik(kon, guru) is not None or lembaga_dari_anggota(kon, guru) is not None


def buat_lembaga(kon: sqlite3.Connection, *, nama: str, pemilik: str) -> int:
    """Buat lembaga; pemilik belum boleh memiliki/menjadi anggota lembaga mana pun."""
    pemilik = _bersih_nama(pemilik)
    nama = nama.strip() if isinstance(nama, str) else ""
    if not 1 <= len(nama) <= BATAS_NAMA:
        raise PenolakanLembaga("nama lembaga tidak sah")
    if _sudah_terikat(kon, pemilik):
        raise PenolakanLembaga("guru sudah terikat pada lembaga")
    return int(kon.execute(
        "INSERT INTO lembaga (nama, pemilik) VALUES (?, ?)", (nama, pemilik)
    ).lastrowid)


def tambah_anggota(kon: sqlite3.Connection, *, lembaga_id: int, guru: str) -> None:
    """Tambah guru anggota; satu guru hanya satu lembaga dan pemilik bukan anggota."""
    guru = _bersih_nama(guru)
    if kon.execute("SELECT 1 FROM lembaga WHERE id = ?", (lembaga_id,)).fetchone() is None:
        raise PenolakanLembaga("lembaga tidak ada")
    if _sudah_terikat(kon, guru):
        raise PenolakanLembaga("guru sudah terikat pada lembaga")
    kon.execute(
        "INSERT INTO anggota_lembaga (lembaga_id, guru) VALUES (?, ?)", (lembaga_id, guru)
    )


def bubarkan_lembaga(kon: sqlite3.Connection, *, lembaga_id: int) -> None:
    """Hapus lembaga beserta keanggotaannya; anak dan jejak pindah tetap ada.

    ``pindah_siswa.lembaga_id`` bukan FK, jadi jejak lama tidak ikut terhapus.
    """
    kon.execute("DELETE FROM anggota_lembaga WHERE lembaga_id = ?", (lembaga_id,))
    if kon.execute("DELETE FROM lembaga WHERE id = ?", (lembaga_id,)).rowcount != 1:
        raise PenolakanLembaga("lembaga tidak ada")


def nama_lembaga_terikat(kon: sqlite3.Connection, guru: str):
    """Nama lembaga tempat ``guru`` menjadi pemilik/anggota, atau None."""
    baris = lembaga_milik(kon, guru) or lembaga_dari_anggota(kon, guru)
    return baris["nama"] if baris is not None else None


def jumlah_anak_guru(kon: sqlite3.Connection, guru: str) -> int:
    """Jumlah anak yang dipegang ``guru`` (untuk teks konfirmasi lepas)."""
    return int(kon.execute(
        "SELECT COUNT(*) FROM siswa WHERE pemilik = ?", (guru,)).fetchone()[0])


def lepas_anggota(kon: sqlite3.Connection, *, lembaga_id: int, guru: str) -> int:
    """Lepas anggota dari lembaga; anaknya TETAP milik guru itu. Hasilnya jumlah anak yang tetap dipegang.

    Dipanggil di dalam ``BEGIN IMMEDIATE`` pemanggil. Satu-satunya tulisan: hapus baris keanggotaan
    (``siswa``, sesi, dan jejak pindah lama tidak disentuh; keputusan Pemilik KP-33, 2 Des 2026). Bukan anggota
    (termasuk pemilik lembaga atau lembaga yang salah) ditolak tanpa menulis apa pun.
    """
    if kon.execute(
        "SELECT 1 FROM anggota_lembaga WHERE lembaga_id = ? AND guru = ?", (lembaga_id, guru)
    ).fetchone() is None:
        raise PenolakanLembaga("guru bukan anggota lembaga ini")
    jumlah = jumlah_anak_guru(kon, guru)
    if kon.execute(
        "DELETE FROM anggota_lembaga WHERE lembaga_id = ? AND guru = ?", (lembaga_id, guru)
    ).rowcount != 1:
        raise RuntimeError("keanggotaan berubah saat dilepas")
    return jumlah


def daftar_lembaga(kon: sqlite3.Connection) -> Tuple[Tuple[sqlite3.Row, Tuple[str, ...]], ...]:
    """Semua lembaga beserta anggotanya, untuk halaman admin."""
    return tuple(
        (baris, anggota(kon, int(baris["id"])))
        for baris in kon.execute("SELECT id, nama, pemilik FROM lembaga ORDER BY nama, id")
    )


def guru_terikat(kon: sqlite3.Connection) -> frozenset:
    """Nama guru yang sudah menjadi pemilik atau anggota lembaga mana pun."""
    return frozenset(
        r[0] for r in kon.execute(
            "SELECT pemilik FROM lembaga UNION SELECT guru FROM anggota_lembaga")
    )


def _anak_guru(kon: sqlite3.Connection, guru: str) -> Tuple[AnakRingkas, ...]:
    baris = kon.execute(
        """SELECT w.id, w.nama,
             (SELECT COUNT(*) FROM sesi s
               WHERE s.siswa_id = w.id AND s.dibatalkan IS NULL),
             (SELECT MAX(s.tanggal) FROM sesi s
               WHERE s.siswa_id = w.id AND s.dibatalkan IS NULL),
             (SELECT COUNT(*) FROM sesi s
               WHERE s.siswa_id = w.id AND s.dibatalkan IS NULL
                 AND s.selesai IS NOT NULL AND s.dikonfirmasi_guru IS NULL)
           FROM siswa w WHERE w.pemilik = ? ORDER BY w.nama, w.id""",
        (guru,),
    ).fetchall()
    return tuple(AnakRingkas(int(r[0]), r[1], int(r[2]), r[3] or "", int(r[4])) for r in baris)


def ringkasan(kon: sqlite3.Connection, lembaga) -> Tuple[GuruRingkas, ...]:
    """Agregat per guru (pemilik dulu, anggota urut abjad); tanpa isi belajar.

    Akun tak terbaca melempar `auth.AkunTakTerbaca` (gagal tertutup); pemanggil menjawab 503.
    """
    guru = (lembaga["pemilik"], *anggota(kon, int(lembaga["id"])))
    import auth
    semua = auth.muat_akun_ketat()
    return tuple(GuruRingkas(g, _anak_guru(kon, g), guru_aktif(g, semua)) for g in guru)


def guru_aktif(nama: str, semua_akun=None) -> bool:
    """Akun guru ada dan TIDAK dinonaktifkan; satu-satunya syarat tujuan pindah anak (KP-35, T4c-4).

    Nama dicocokkan PERSIS (sama dengan pembanding `pemilik`/anggota di tempat lain); `semua_akun` = daftar
    akun yang sudah dimuat (hindari baca ulang sandi.json per guru). Akun tak terbaca melempar
    `auth.AkunTakTerbaca` (gagal tertutup, bukan "tidak ada guru aktif"; pemanggil menjawab 503).

    Race yang DITERIMA (T4c-4 #1, tanpa perubahan perilaku): akun dibaca dari berkas di luar kunci DB. Bila admin
    menonaktifkan guru bersamaan dengan pindah, hasilnya anak berada di guru yang baru dinonaktifkan. Keadaan itu
    sah dan juga dicapai bila admin menonaktifkan guru pemegang anak lembaga: anak tetap tampil di /lembaga dan
    bisa dipindah koordinator ke guru aktif.
    """
    if not isinstance(nama, str):
        return False
    if semua_akun is None:
        import auth
        semua_akun = auth.muat_akun_ketat()
    return any(a.get("pengguna") == nama and a.get("peran") == "guru" and not a.get("dinonaktifkan")
               for a in semua_akun)


def _sesi_berjalan(kon: sqlite3.Connection, siswa_id: int) -> bool:
    if kon.execute(
        """SELECT 1 FROM sesi WHERE siswa_id = ? AND dibatalkan IS NULL
             AND dikonfirmasi_guru IS NULL
             AND (mulai IS NOT NULL OR selesai IS NOT NULL) LIMIT 1""",
        (siswa_id,),
    ).fetchone():
        return True
    # Tabel receipt foto bersifat opt-in; periksa hanya bila ada.
    if kon.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='operasi_foto_baca'"
    ).fetchone() is None:
        return False
    tanda = ",".join("?" for _ in _STATUS_FOTO_BELUM_FINAL)
    return kon.execute(
        "SELECT 1 FROM operasi_foto_baca o JOIN sesi s ON s.id = o.sesi_id "
        "WHERE s.siswa_id = ? AND o.status IN (%s) LIMIT 1" % tanda,
        (siswa_id, *_STATUS_FOTO_BELUM_FINAL),
    ).fetchone() is not None


def _nama_terpakai(kon: sqlite3.Connection, nama: str, pemilik: str) -> bool:
    return kon.execute(
        "SELECT 1 FROM siswa WHERE nama = ? COLLATE NOCASE AND pemilik = ?", (nama, pemilik)
    ).fetchone() is not None


def nama_bebas(kon: sqlite3.Connection, nama: str, pemilik: str,
               dipesan: Iterable[str] = ()) -> Optional[str]:
    """Nama anak yang belum dipakai ``pemilik``: apa adanya, atau "nama (2)", "(3)", ...

    Perbandingan tidak peduli huruf besar/kecil (seperti pencarian lama). ``dipesan`` =
    nama yang sedang dibagikan dalam satu operasi dan belum tertulis di DB. Hanya membaca.
    Mengembalikan None bila sampai "(99)" masih bentrok.
    """
    pesanan = frozenset(n.casefold() for n in dipesan)
    for urut in range(1, BATAS_PEMBEDA + 1):
        calon = nama if urut == 1 else "%s (%d)" % (nama, urut)
        if calon.casefold() not in pesanan and not _nama_terpakai(kon, calon, pemilik):
            return calon
    return None


def _rencana_nama(kon: sqlite3.Connection, anak, pemilik: str) -> Tuple[Tuple[int, str], ...]:
    """(id, nama baru di ``pemilik``) per anak; anak sekelompok saling diberi pembeda."""
    dipesan: list = []
    rencana = []
    for a in anak:
        nama_baru = nama_bebas(kon, a["nama"], pemilik, dipesan)
        if nama_baru is None:
            raise PenolakanNamaAnak("pembeda nama anak habis di pemilik lembaga")
        dipesan.append(nama_baru)
        rencana.append((int(a["id"]), nama_baru))
    return tuple(rencana)


def _tulis_pindah(kon: sqlite3.Connection, *, lembaga_id: int, siswa_id: int,
                  dari: str, ke: str, nama_baru: str, oleh: str) -> None:
    """Satu UPDATE kepemilikan (dijaga pemilik lama, rowcount dicek) lalu satu jejak."""
    kur = kon.execute(
        "UPDATE siswa SET pemilik = ?, nama = ? WHERE id = ? AND pemilik = ?",
        (ke, nama_baru, siswa_id, dari),
    )
    if kur.rowcount != 1:
        raise RuntimeError("kepemilikan anak berubah saat dipindahkan")
    kon.execute(
        "INSERT INTO pindah_siswa (siswa_id, lembaga_id, dari, ke, oleh) VALUES (?,?,?,?,?)",
        (siswa_id, lembaga_id, dari, ke, oleh),
    )


def _penghuni(kon: sqlite3.Connection, lembaga) -> frozenset:
    return frozenset((lembaga["pemilik"], *anggota(kon, int(lembaga["id"]))))


def pindahkan(kon: sqlite3.Connection, *, oleh: str, siswa_id: int, ke: str) -> HasilPindah:
    """Pindahkan anak ke guru lain di lembaga yang sama (di dalam BEGIN IMMEDIATE).

    Urutan: kewenangan dulu (status ``tidak_berwenang`` tanpa membedakan sebab),
    lalu penolakan bisnis. Nama kembar di tujuan tidak menolak: nama anak diberi
    pembeda ("nama (2)") dalam UPDATE yang sama; ``bentrok_nama`` hanya bila pembeda
    habis. Penulisan hanya di akhir: satu UPDATE kepemilikan yang dijaga pemilik lama,
    lalu satu baris jejak.
    """
    lembaga = lembaga_milik(kon, oleh)
    if lembaga is None or not isinstance(siswa_id, int) or not isinstance(ke, str):
        return HasilPindah(STATUS_TIDAK_BERWENANG)
    penghuni = _penghuni(kon, lembaga)
    anak = kon.execute("SELECT nama, pemilik FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    if anak is None or anak["pemilik"] not in penghuni or ke not in penghuni or not guru_aktif(ke):
        return HasilPindah(STATUS_TIDAK_BERWENANG)
    dari = anak["pemilik"]
    if ke == dari:
        return HasilPindah(STATUS_SAMA, dari)
    nama_baru = nama_bebas(kon, anak["nama"], ke)
    if nama_baru is None:
        return HasilPindah(STATUS_BENTROK_NAMA, dari)
    if _sesi_berjalan(kon, siswa_id):
        return HasilPindah(STATUS_SESI_BERJALAN, dari)
    _tulis_pindah(kon, lembaga_id=int(lembaga["id"]), siswa_id=siswa_id,
                  dari=dari, ke=ke, nama_baru=nama_baru, oleh=oleh)
    return HasilPindah(STATUS_OK, dari, nama_baru)


def _bentuk_batch_sah(siswa_ids, ke) -> bool:
    """Daftar id integer tak kosong tanpa duplikat dan tujuan bertipe str."""
    return (
        isinstance(ke, str) and isinstance(siswa_ids, (list, tuple)) and len(siswa_ids) > 0
        and all(isinstance(i, int) and not isinstance(i, bool) for i in siswa_ids)
        and len(set(siswa_ids)) == len(siswa_ids)
    )


def _anak_berwenang(kon: sqlite3.Connection, penghuni, siswa_ids):
    """Baris anak (urut id) bila SEMUA ada dan dipegang penghuni lembaga; selain itu None."""
    anak = []
    for siswa_id in sorted(siswa_ids):
        baris = kon.execute(
            "SELECT id, nama, pemilik FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
        if baris is None or baris["pemilik"] not in penghuni:
            return None
        anak.append(baris)
    return anak


def _tolak_batch(kon: sqlite3.Connection, anak, ke: str) -> Optional[HasilPindahBanyak]:
    """Penolakan bisnis pindah banyak (jumlah = anak bermasalah), atau None bila boleh."""
    sama = sum(1 for a in anak if a["pemilik"] == ke)
    if sama:
        return HasilPindahBanyak(STATUS_SAMA, sama, ke)
    berjalan = sum(1 for a in anak if _sesi_berjalan(kon, int(a["id"])))
    if berjalan:
        return HasilPindahBanyak(STATUS_SESI_BERJALAN, berjalan, ke)
    return None


def pindahkan_banyak(kon: sqlite3.Connection, *, oleh: str, siswa_ids,
                     ke: str) -> HasilPindahBanyak:
    """Pindahkan beberapa anak ke SATU guru lembaga yang sama (di dalam BEGIN IMMEDIATE).

    Semua-atau-tidak-sama-sekali: seluruh predikat diputuskan sebelum menulis apa pun.
    Urutan: kewenangan dulu (pemilik lembaga; SETIAP anak dan tujuan penghuni lembaga yang
    sama; `tidak_berwenang` tanpa membedakan sebab), lalu penolakan bisnis (anak sudah di
    tujuan, sesi berjalan, pembeda nama habis; `jumlah` = anak bermasalah). Nama kembar
    diberi pembeda, termasuk antar anak dalam satu batch. Satu UPDATE + satu jejak per anak.
    """
    lembaga = lembaga_milik(kon, oleh)
    if lembaga is None or not _bentuk_batch_sah(siswa_ids, ke):
        return HasilPindahBanyak(STATUS_TIDAK_BERWENANG)
    if len(siswa_ids) > BATAS_PINDAH_BANYAK:
        return HasilPindahBanyak(STATUS_TERLALU_BANYAK, len(siswa_ids), ke)
    penghuni = _penghuni(kon, lembaga)
    anak = _anak_berwenang(kon, penghuni, siswa_ids) if ke in penghuni and guru_aktif(ke) else None
    if anak is None:
        return HasilPindahBanyak(STATUS_TIDAK_BERWENANG)
    penolakan = _tolak_batch(kon, anak, ke)
    if penolakan is not None:
        return penolakan
    try:
        rencana = _rencana_nama(kon, anak, ke)
    except PenolakanNamaAnak:
        return HasilPindahBanyak(STATUS_BENTROK_NAMA, 0, ke)
    dari = {int(a["id"]): a["pemilik"] for a in anak}
    for siswa_id, nama_baru in rencana:
        _tulis_pindah(kon, lembaga_id=int(lembaga["id"]), siswa_id=siswa_id,
                      dari=dari[siswa_id], ke=ke, nama_baru=nama_baru, oleh=oleh)
    return HasilPindahBanyak(STATUS_OK, len(rencana), ke)
