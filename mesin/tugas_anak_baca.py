"""Data tugas guru untuk sisi ANAK: pertemuan ke-N, tenggat, progres, dan (setelah terkirim) skor + bintang.

Sumber: `guru-tugas.db` (daftar tugas anak), `guru-catatan.db` (tautan ke pertemuan), dan `latihan.db` (koneksi
pemanggil). `siswa_id` selalu dari sesi murid. Sesi yang tidak ada, bukan milik anak ini, atau dibatalkan dibuang.

Palang murid (keputusan Pemilik O1, 29 Nov 2026): skor benar/total, bintang, dan NOMOR soal yang belum tepat hanya
keluar untuk sesi yang SUDAH dikirim. Kunci, jawaban benar, malrule, kode diagnosis, dan pembahasan tidak pernah
dibaca di sini. Sesi yang belum dikirim hanya memberi jumlah soal yang sudah diisi.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import guru_catatan_dasar as catatan
import guru_pertemuan_aturan as pertemuan
import guru_tugas_baca as baca
import guru_tugas_dasar as dasar
import guru_tugas_pertemuan as gtp

AMBANG_TIGA_BINTANG = 0.85
AMBANG_DUA_BINTANG = 0.6
BINTANG_MIN_TERKIRIM = 1

# Progres: soal sesi milik anak ini yang isiannya tidak kosong. Hanya kolom `jawaban` anak sendiri yang dibaca.
_SQL_PROGRES = (
    "SELECT ss.sesi_id AS sesi_id, COUNT(ss.id) AS jumlah, "
    "SUM(CASE WHEN TRIM(COALESCE(j.jawaban,''))<>'' THEN 1 ELSE 0 END) AS dijawab "
    "FROM sesi_soal ss JOIN sesi s ON s.id=ss.sesi_id AND s.siswa_id=? AND s.dibatalkan IS NULL "
    "LEFT JOIN jawaban j ON j.sesi_soal_id=ss.id "
    "WHERE ss.sesi_id=? GROUP BY ss.sesi_id"
)
# Nomor soal yang belum tepat: hanya untuk sesi yang SUDAH dikirim (s.selesai terisi). Soal kosong ikut terhitung.
_SQL_NOMOR_BELUM_TEPAT = (
    "SELECT ss.nomor AS nomor FROM sesi_soal ss "
    "JOIN sesi s ON s.id=ss.sesi_id AND s.siswa_id=? AND s.dibatalkan IS NULL AND s.selesai IS NOT NULL "
    "LEFT JOIN jawaban j ON j.sesi_soal_id=ss.id "
    "LEFT JOIN diagnosis d ON d.jawaban_id=j.id "
    "WHERE ss.sesi_id=? AND COALESCE(d.benar,0)=0 ORDER BY ss.nomor"
)
_SQL_WAKTU_KIRIM = "SELECT selesai FROM sesi WHERE id=? AND siswa_id=? AND dibatalkan IS NULL"
_SQL_MULAI_PERTEMUAN = (
    "SELECT sesi_id, mulai FROM tugas_pertemuan "
    "WHERE siswa_id = ? AND sesi_id IN ({tanda})"
)


def _baca_mulai_sesi(kon, siswa_id: int, sesi_ids: List[int]) -> Dict[int, str]:
    hasil: Dict[int, str] = {}
    for awal in range(0, len(sesi_ids), gtp.PANJANG_POTONGAN_SESI):
        potongan = sesi_ids[awal:awal + gtp.PANJANG_POTONGAN_SESI]
        sql = _SQL_MULAI_PERTEMUAN.format(tanda=", ".join("?" * len(potongan)))
        for sesi_id, mulai in kon.execute(sql, (siswa_id, *potongan)).fetchall():
            hasil[int(sesi_id)] = mulai
    return hasil


def _mulai_untuk_sesi(siswa_id: int, sesi_ids: List[int], *, path=None) -> Dict[int, str]:
    """Waktu mulai pertemuan per `sesi_id` untuk tugas anak yang tertaut ke pertemuan. Tidak membuat berkas."""
    daftar = sorted({int(s) for s in sesi_ids})
    if not daftar:
        return {}
    return catatan.baca(lambda kon: _baca_mulai_sesi(kon, siswa_id, daftar), {}, path=path)


def ambang_bintang() -> Tuple[float, float]:
    """(tiga, dua) dari Pengaturan les admin; bawaan 0.85 dan 0.6."""
    import pengaturan_les
    atur = pengaturan_les.semua()
    return atur["bintang_tiga_persen"] / 100, atur["bintang_dua_persen"] / 100


def jumlah_bintang(benar: int, total: int, ambang: Optional[Tuple[float, float]] = None) -> int:
    """Bintang tugas terkirim: 3 bila >= ambang tiga (bawaan 85%), 2 bila >= ambang dua (60%), selain itu 1."""
    if type(benar) is not int or type(total) is not int or total < 1 or not 0 <= benar <= total:
        raise ValueError("Skor tugas tidak sah.")
    tiga, dua = (AMBANG_TIGA_BINTANG, AMBANG_DUA_BINTANG) if ambang is None else ambang
    rasio = benar / total
    if rasio >= tiga:
        return 3
    if rasio >= dua:
        return 2
    return BINTANG_MIN_TERKIRIM


def _progres(kon, siswa_id: int, sesi_id: int) -> Tuple[int, int]:
    baris = kon.execute(_SQL_PROGRES, (siswa_id, sesi_id)).fetchone()
    if baris is None:
        return 0, 0
    return int(baris["dijawab"] or 0), int(baris["jumlah"])


def _nomor_belum_tepat(kon, siswa_id: int, sesi_id: int) -> Tuple[int, ...]:
    return tuple(int(b["nomor"]) for b in kon.execute(_SQL_NOMOR_BELUM_TEPAT, (siswa_id, sesi_id)).fetchall())


def _waktu_kirim(kon, siswa_id: int, sesi_id: int) -> Optional[str]:
    baris = kon.execute(_SQL_WAKTU_KIRIM, (siswa_id, sesi_id)).fetchone()
    return None if baris is None else baris["selesai"]


def _hasil_terkirim(kon, siswa_id: int, sesi_id: int, skor: dict, ambang=None) -> dict:
    benar, total = skor["benar"], skor["total"]
    bintang = jumlah_bintang(benar, total, ambang) if total >= 1 else 0
    return {"benar": benar, "bintang": bintang, "belum_tepat": _nomor_belum_tepat(kon, siswa_id, sesi_id),
            "dikirim": _waktu_kirim(kon, siswa_id, sesi_id)}


def _item(kon, siswa_id: int, tugas: dict, skor: dict, tautan: Optional[dict], ambang=None,
          mulai_pertemuan: Optional[str] = None) -> dict:
    sesi_id = tugas["sesi_id"]
    dijawab, jumlah = _progres(kon, siswa_id, sesi_id)
    mulai = None if tautan is None else tautan.get("mulai", mulai_pertemuan)
    item = {
        "sesi_id": sesi_id, "topik": tugas["topik"], "label": pertemuan.label_topik(tugas["topik"]),
        "guru_akun": tugas["guru_akun"], "tenggat_tanggal": tugas["tenggat"],
        "pertemuan_ke": None if tautan is None else tautan["pertemuan_ke"],
        "tenggat_waktu": None if tautan is None else tautan["tenggat"],
        "pertemuan_ref": None if tautan is None else tautan.get("pertemuan_ref"),
        "mulai_pertemuan": mulai,
        "selesai": skor["selesai"], "dijawab": dijawab, "jumlah": jumlah,
        "benar": None, "bintang": 0, "belum_tepat": (), "dikirim": None,
        "sumber": tugas.get("sumber") or "bank",
    }
    if skor["selesai"]:
        item.update(_hasil_terkirim(kon, siswa_id, sesi_id, skor, ambang))
    return item


def tugas_anak(kon_belajar, siswa_id: int, *, path_tugas=None, path_catatan=None) -> List[dict]:
    """Semua tugas guru anak ini yang sesinya ada dan tidak dibatalkan, urutan `guru_tugas_dasar.daftar_siswa`.

    Tiap item: sesi_id, topik, label, guru_akun, tenggat_tanggal (YYYY-MM-DD atau None), pertemuan_ke,
    tenggat_waktu (UTC baku), dan mulai_pertemuan (UTC baku) bila tertaut ke pertemuan, selesai, dijawab, jumlah;
    untuk yang terkirim juga benar, bintang, belum_tepat (nomor soal), dan dikirim (waktu). Galat baca dibiarkan
    naik ke pemanggil.
    """
    if type(siswa_id) is not int or siswa_id < 1:
        raise ValueError("ID siswa tidak sah.")
    daftar = dasar.daftar_siswa(siswa_id, path=path_tugas)
    if not daftar:
        return []
    skor = baca.skor_ringkas(kon_belajar, [(t["sesi_id"], siswa_id) for t in daftar])
    tautan = gtp.pertemuan_untuk_sesi(siswa_id, list(skor), path=path_catatan)
    mulai_map = _mulai_untuk_sesi(siswa_id, [s for s in skor if s in tautan], path=path_catatan) if tautan else {}
    ambang = ambang_bintang()
    return [_item(kon_belajar, siswa_id, t, skor[t["sesi_id"]], tautan.get(t["sesi_id"]), ambang,
                  mulai_map.get(t["sesi_id"]))
            for t in daftar if t["sesi_id"] in skor]


def tugas_satu(kon_belajar, siswa_id: int, sesi_id: int, **path) -> Optional[dict]:
    """Satu tugas anak ini menurut id sesi, atau None (bukan tugas, bukan milik, dibatalkan)."""
    return next((t for t in tugas_anak(kon_belajar, siswa_id, **path) if t["sesi_id"] == sesi_id), None)


_SQL_STATUS_NOMOR = (
    "SELECT ss.nomor AS nomor, TRIM(COALESCE(j.jawaban,''))<>'' AS dijawab, "
    "TRIM(COALESCE(j.cara,''))<>'' AS ada_cara FROM sesi_soal ss "
    "JOIN sesi s ON s.id=ss.sesi_id AND s.siswa_id=? AND s.dibatalkan IS NULL "
    "LEFT JOIN jawaban j ON j.sesi_soal_id=ss.id WHERE ss.sesi_id=? ORDER BY ss.nomor"
)


_SQL_BENTUK_SESI = "SELECT mode, format_jawaban FROM sesi WHERE id=? AND siswa_id=?"
MODE_DRILL = "drill"
FORMAT_PILIHAN_GANDA = "pilihan_ganda"


def status_nomor(kon_belajar, siswa_id: int, sesi_id: int) -> List[Tuple[int, bool]]:
    """(nomor, sudah diisi) tiap soal sesi milik anak ini, untuk layar Kirim tugas. Tanpa kebenaran jawaban."""
    return [(int(b["nomor"]), bool(b["dijawab"])) for b in kon_belajar.execute(_SQL_STATUS_NOMOR, (siswa_id, sesi_id))]


def nomor_tanpa_cara(kon_belajar, siswa_id: int, sesi_id: int) -> List[int]:
    """Nomor soal yang sudah dijawab tetapi "Caraku"-nya kosong, untuk sesi isian non-drill.

    Jawaban tanpa cara tidak dinilai (diagnosis N, ditanyakan guru lisan), jadi tidak ikut terhitung benar di layar
    Terkirim. Layar Kirim mengingatkan anak lebih dulu. Hanya membaca isian anak sendiri; sesi pilihan ganda dan
    Latihan Cepat (drill) tidak memakai Caraku, jadi hasilnya [].
    """
    bentuk = kon_belajar.execute(_SQL_BENTUK_SESI, (sesi_id, siswa_id)).fetchone()
    if bentuk is None or bentuk["mode"] == MODE_DRILL or bentuk["format_jawaban"] == FORMAT_PILIHAN_GANDA:
        return []
    return [int(b["nomor"]) for b in kon_belajar.execute(_SQL_STATUS_NOMOR, (siswa_id, sesi_id))
            if b["dijawab"] and not b["ada_cara"]]


def sesi_tugas(siswa_id: int, *, path_tugas=None) -> frozenset:
    """Id sesi yang tercatat sebagai tugas guru untuk anak ini. Galat baca = kosong (alur latihan biasa, lebih ketat)."""
    try:
        return frozenset(t["sesi_id"] for t in dasar.daftar_siswa(siswa_id, path=path_tugas))
    except (dasar.GalatTugas, ValueError, OSError):
        return frozenset()


def adalah_tugas(siswa_id: int, sesi_id: int, *, path_tugas=None) -> bool:
    """True bila sesi ini tercatat sebagai tugas guru untuk anak ini. Galat baca = False (alur latihan biasa)."""
    return sesi_id in sesi_tugas(siswa_id, path_tugas=path_tugas)


def total_bintang(daftar: List[dict]) -> int:
    return sum(t["bintang"] for t in daftar if t["selesai"])


def milik_paket(tugas: dict, id_awal: str) -> bool:
    """Tugas tertaut ke pertemuan paket `id_awal` (order Private atau kelompok Mini), bukan paket sebelumnya."""
    ref = tugas.get("pertemuan_ref")
    return type(ref) is str and ref.startswith(id_awal + ":")


def ringkas_per_pertemuan(daftar: List[dict], id_awal: Optional[str] = None) -> Dict[int, dict]:
    """`{pertemuan_ke: tugas}` untuk tugas yang tertaut; bila satu pertemuan punya beberapa, yang pertama di daftar.

    `id_awal` diisi = hanya tugas paket itu (nomor pertemuan 1-8 berulang di tiap paket).
    """
    hasil: Dict[int, dict] = {}
    for t in daftar:
        if id_awal is not None and not milik_paket(t, id_awal):
            continue
        if t["pertemuan_ke"] is not None and t["pertemuan_ke"] not in hasil:
            hasil[t["pertemuan_ke"]] = t
    return hasil
