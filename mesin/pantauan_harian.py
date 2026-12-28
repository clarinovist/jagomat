"""Pantauan harian: salin hitungan tanpa identitas dari DB belajar ke `pantauan.db` sebelum bahan cek disapu.

Dipanggil `cek_retensi` sebelum sapuan. DB belajar hanya DIBACA (tanpa tulis, tanpa commit). Tiap cek dicatat
tepat sekali: penanda `(cek_id, selesai_pada)` dan kenaikan agregat berada dalam satu transaksi.

Zona waktu: `cek_gratis.selesai_pada` sudah WIB (salinan `sesi.selesai`, `datetime('now','+7 hours')`), sedangkan
`cek_gratis.dibuat` dan `asal_daftar.dibuat` UTC naif. Bulan dan tanggal yang disimpan selalu WIB.
"""
from __future__ import annotations

import sqlite3
from datetime import timedelta

import pantauan_dasar
from auth import id_akun_sah
from cek_gratis_skor import FORMAT_WAKTU, waktu_baku
from cek_ringkasan_admin import per_materi

TENGGANG_ASAL_DAFTAR = timedelta(days=1)
_GALAT_SATU_CEK = (ValueError, LookupError, TypeError, sqlite3.IntegrityError)

# JOIN ke sesi dan siswa: cek yang bahannya sudah hilang atau anaknya sudah tidak ada tidak ikut.
_SQL_SELESAI = """SELECT c.id, c.sesi_id, c.id_akun, c.selesai_pada, p.kelas_sekolah
    FROM cek_gratis c
    JOIN sesi s ON s.id = c.sesi_id
    JOIN siswa w ON w.id = c.siswa_id
    LEFT JOIN profil_belajar p ON p.siswa_id = c.siswa_id
    WHERE c.selesai_pada IS NOT NULL
    ORDER BY c.id"""
# Per keluarga: cek dari mode anak memakai id akun anak, jadi pemiliknya dicari lewat sambungan wali yang aktif.
_SQL_MULAI = """SELECT w.id_akun, MIN(c.dibuat)
    FROM cek_gratis c
    JOIN wali_anak w ON w.siswa_id = c.siswa_id AND w.dicabut IS NULL
    GROUP BY w.id_akun"""
_SQL_PENANDA = """INSERT INTO materi_tercatat (cek_id, selesai_pada) VALUES (?, ?)
    ON CONFLICT (cek_id, selesai_pada) DO NOTHING"""
_SQL_MATERI = """INSERT INTO materi_cek (bulan, kelas, materi, anak, benar, total) VALUES (?, ?, ?, 1, ?, ?)
    ON CONFLICT (bulan, kelas, materi) DO UPDATE SET
        anak = anak + 1, benar = benar + excluded.benar, total = total + excluded.total"""
_SQL_SIMPAN_MULAI = """INSERT INTO mulai_cek (id_akun, tanggal) VALUES (?, ?)
    ON CONFLICT (id_akun) DO UPDATE SET tanggal = excluded.tanggal WHERE excluded.tanggal < mulai_cek.tanggal"""


def _periksa_akun_hidup(akun_hidup) -> None:
    """Guard: daftar akun gagal dibaca tidak boleh berubah menjadi 'semua akun mati'."""
    if type(akun_hidup) not in (set, frozenset) or not akun_hidup:
        raise ValueError("daftar akun hidup harus himpunan tidak kosong")
    if not all(id_akun_sah(i) for i in akun_hidup):
        raise ValueError("daftar akun hidup memuat id_akun tidak sah")


def _gabung_materi(rincian) -> dict:
    """{materi: (benar, total)}; label kembar dalam satu cek digabung agar `anak` naik satu saja."""
    hasil = {}
    for butir in rincian:
        benar, total = hasil.get(butir["materi"], (0, 0))
        hasil = {**hasil, butir["materi"]: (benar + butir["benar"], total + butir["total"])}
    return hasil


def _tambah_materi(pk, bulan: str, kelas: int, materi: dict) -> None:
    pk.executemany(_SQL_MATERI, [(bulan, kelas, nama, benar, total) for nama, (benar, total) in materi.items()])


def _catat_cek(kon, pk, baris) -> bool:
    """Catat satu cek; False bila belum dinilai (tanpa penanda) atau sudah bertanda."""
    rincian, dinilai = per_materi(kon, baris["sesi_id"])
    if not dinilai or not rincian:
        return False
    bulan = waktu_baku(baris["selesai_pada"]).strftime("%Y-%m")
    kelas = baris["kelas_sekolah"] or pantauan_dasar.KELAS_TAK_DIKETAHUI  # CHECK profil: NULL atau 1..6
    with pantauan_dasar.transaksi(pk):
        if pk.execute(_SQL_PENANDA, (baris["id"], baris["selesai_pada"])).rowcount != 1:
            return False
        _tambah_materi(pk, bulan, kelas, _gabung_materi(rincian))
    return True


def _catat_materi(kon, pk, akun_hidup) -> tuple:
    """(dicatat, gagal). Data satu cek yang rusak tidak menahan cek lain; galat DB pantauan sendiri diteruskan."""
    dicatat = gagal = 0
    for baris in kon.execute(_SQL_SELESAI).fetchall():
        if baris["id_akun"] not in akun_hidup:
            continue
        try:
            dicatat += _catat_cek(kon, pk, baris)
        except _GALAT_SATU_CEK:
            gagal += 1
    return dicatat, gagal


def _catat_mulai(kon, pk, akun_hidup) -> int:
    """Simpan tanggal mulai cek (WIB) paling awal per akun orang tua; baris cek belum selesai hilang setelah 7 hari."""
    baru = [(id_akun, (waktu_baku(dibuat) + pantauan_dasar.SELISIH_WIB).date().isoformat())
            for id_akun, dibuat in kon.execute(_SQL_MULAI).fetchall() if id_akun in akun_hidup]
    with pantauan_dasar.transaksi(pk):
        return sum(pk.execute(_SQL_SIMPAN_MULAI, butir).rowcount for butir in baru)


def _hapus_akun(pk, tabel: str, daftar_id) -> int:
    """`tabel` hanya nama konstanta dari modul ini."""
    return pk.executemany("DELETE FROM %s WHERE id_akun = ?" % tabel, [(i,) for i in daftar_id]).rowcount


def _rekonsiliasi(kon, pk, akun_hidup, waktu) -> dict:
    """Buang baris akun mati dan penanda cek yang barisnya sudah dihapus (id cek AUTOINCREMENT, tidak dipakai ulang).

    `asal_daftar` diberi tenggang: pendaftaran yang sedang berjalan belum terlihat."""
    batas = (waktu - TENGGANG_ASAL_DAFTAR).strftime(FORMAT_WAKTU)
    cek_ada = {r[0] for r in kon.execute("SELECT id FROM cek_gratis")}
    with pantauan_dasar.transaksi(pk):
        yatim = [(r[0],) for r in pk.execute("SELECT DISTINCT cek_id FROM materi_tercatat") if r[0] not in cek_ada]
        pk.executemany("DELETE FROM materi_tercatat WHERE cek_id = ?", yatim)
        mulai = [r[0] for r in pk.execute("SELECT id_akun FROM mulai_cek") if r[0] not in akun_hidup]
        asal = [r[0] for r in pk.execute("SELECT id_akun FROM asal_daftar WHERE dibuat < ?", (batas,))
                if r[0] not in akun_hidup]
        return {"mulai_dihapus": _hapus_akun(pk, "mulai_cek", mulai),
                "asal_dihapus": _hapus_akun(pk, "asal_daftar", asal)}


def jalankan(kon, akun_hidup, sekarang, *, path=None) -> dict:
    """Catat agregat per materi dan tanggal mulai, lalu rekonsiliasi; hasil hanya agregat jumlah.

    `kon` = koneksi DB belajar (hanya dibaca). `sekarang` = ISO UTC. Galat diteruskan ke pemanggil.
    """
    _periksa_akun_hidup(akun_hidup)
    waktu = waktu_baku(sekarang)
    with pantauan_dasar.buka_tulis(path) as pk:
        dihapus = _rekonsiliasi(kon, pk, akun_hidup, waktu)  # lebih dulu: janji hapus tidak bergantung pencatatan
        dicatat, gagal = _catat_materi(kon, pk, akun_hidup)
        mulai = _catat_mulai(kon, pk, akun_hidup)
    return {"cek_dicatat": dicatat, "cek_gagal": gagal, "mulai_dicatat": mulai, **dihapus}
