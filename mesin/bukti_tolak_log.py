"""Log alasan penolakan jalur unggah bukti kelas: satu baris JSON ke stdout, tanpa data pribadi.

Baris berbentuk `{"tolak_bukti": {"rute", "kode", "alasan"}}`. Tanpa nama berkas, SHA, akun, siswa, order, token, atau isi.
Alasan hanya dari ALASAN_DIKENAL; nilai lain dicatat sebagai `lain`. `catat` tidak pernah melempar: log yang gagal
tidak boleh menggagalkan respons unggah, dan galatnya cukup dilaporkan ke stderr sebagai teks tetap.
"""
import json
import sys

ALASAN_DIKENAL = frozenset({"duplikat", "tak_ada_tagihan", "batas_bukti", "tirai", "besar", "tipe", "kosong", "terbaca",
                            "token", "ditahan", "laju"})
ALASAN_LAIN = "lain"
COPY_GALAT_CATAT = "bukti_tolak_log: gagal mencatat penolakan"


def _alasan_aman(alasan) -> str:
    return alasan if alasan in ALASAN_DIKENAL else ALASAN_LAIN


def _baris(rute: str, kode: int, alasan) -> str:
    isi = {"tolak_bukti": {"rute": rute, "kode": kode, "alasan": _alasan_aman(alasan)}}
    return json.dumps(isi, sort_keys=True)


def _lapor_galat_catat() -> None:
    try:
        sys.stderr.write(COPY_GALAT_CATAT + "\n")
    except Exception:  # noqa: BLE001 - tidak ada saluran lain untuk melapor; respons unggah tetap jalan
        return


def catat(rute: str, kode: int, alasan) -> None:
    try:
        sys.stdout.write(_baris(rute, kode, alasan) + "\n")
        sys.stdout.flush()
    except Exception:  # noqa: BLE001 - log tidak boleh menggagalkan respons unggah
        _lapor_galat_catat()
