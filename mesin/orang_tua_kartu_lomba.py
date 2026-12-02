"""Kartu "Persiapan lomba" di halaman orang tua (baca-saja): ringkasan Latihan Lomba anak yang ditugaskan Guru.

Tampil hanya bila gerbang `contest_gate.aktif_untuk` hidup (sakelar `OSN_LOMBA` DAN penugasan aktif anak itu);
selain itu `kartu` mengembalikan "" tanpa membaca data Lomba. Isi: nama lomba dan hitung mundur, latihan minggu
ini (sesi sah, Senin-Minggu WIB), nilai terbaik per mode, simulasi terakhir, dan topik yang paling perlu dilatih.
Tidak pernah memuat soal, kunci, jawaban benar, pembahasan, malrule, kode diagnosis, atau kontak. Galat baca
menghasilkan "" (fail-closed); hanya jenis galatnya yang dicatat.
"""
from __future__ import annotations

import datetime
import html
import logging
import time
from dataclasses import dataclass
from typing import Optional, Sequence

import contest_anak
import contest_core as C
import contest_gate
import contest_paket as PK
import contest_results as R
from contest_format import OFFSET_WIB_DETIK

_log = logging.getLogger(__name__)

WIB = datetime.timezone(datetime.timedelta(seconds=OFFSET_WIB_DETIK))
ID_KARTU = "ortu-persiapan-lomba"
JUDUL = "Persiapan lomba"
COPY_BELUM_LATIHAN = "Belum ada latihan minggu ini."
COPY_LATIHAN_MINGGU = "Latihan minggu ini: %d sesi"
COPY_NILAI_LATIHAN = "Nilai terbaik Latihan: %d/%d"
COPY_NILAI_SIMULASI = "Nilai terbaik Simulasi: %d/%d"
COPY_SIMULASI_TERAKHIR = "Simulasi terakhir: %d/%d"
COPY_PERLU_DILATIH = "Paling perlu dilatih: %s"


@dataclass(frozen=True)
class RingkasLomba:
    nama_lomba: str
    hitung_mundur: str
    sesi_minggu_ini: int
    jumlah_latihan: int
    nilai_terbaik_latihan: Optional[int]
    jumlah_simulasi: int
    nilai_terbaik_simulasi: Optional[int]
    simulasi_terakhir: Optional[int]
    topik_perlu_dilatih: Optional[str]


def waktu_kini() -> int:
    """Epoch detik dari jam server; dipisah supaya tes bisa memalsukan waktu."""
    return int(time.time())


def awal_minggu_wib(epoch: int) -> int:
    """Epoch 00.00 WIB hari Senin pada minggu yang memuat `epoch` (minggu Senin-Minggu)."""
    hari_sejak_senin = datetime.datetime.fromtimestamp(epoch, tz=WIB).weekday()
    return PK.awal_hari_wib(epoch) - hari_sejak_senin * PK.DETIK_PER_HARI


def sesi_sah_minggu_ini(sesi: Sequence[R.RingkasSesi], kini: int) -> int:
    """Banyak sesi sah (bukan asal kumpul, Latihan maupun Simulasi) yang dimulai sejak Senin 00.00 WIB minggu ini."""
    awal = awal_minggu_wib(kini)
    return sum(1 for s in sesi if not s.asal_kumpul and s.mulai_epoch >= awal)


def nilai_simulasi_terakhir(sesi: Sequence[R.RingkasSesi]) -> Optional[int]:
    """Nilai Simulasi sah yang terakhir selesai; None bila belum ada."""
    sah = [s for s in sesi if not s.asal_kumpul and s.mode == PK.MODE_SIMULASI]
    return sah[-1].nilai if sah else None


def topik_perlu_dilatih(per_topik: Sequence[R.NilaiTopik]) -> Optional[str]:
    """Label topik dengan persen benar terendah di antara topik yang punya soal salah; None bila tak ada yang salah."""
    dengan_salah = [t for t in per_topik if t.total > 0 and t.benar < t.total]
    if not dengan_salah:
        return None
    terlemah = min(dengan_salah, key=lambda t: t.benar / t.total)
    return C.LABEL_TOPIK.get(terlemah.topik, terlemah.topik)


def rakit(ringkas: contest_anak.RingkasAnak, progres: R.Progres) -> RingkasLomba:
    """Gabungkan ringkasan anak dan progres (keduanya baca-saja) menjadi data kartu; tanpa akses DB."""
    paket = ringkas.paket
    return RingkasLomba(
        nama_lomba=paket.nama,
        hitung_mundur=ringkas.hitung_mundur,
        sesi_minggu_ini=sesi_sah_minggu_ini(progres.sesi, ringkas.sekarang),
        jumlah_latihan=paket.jumlah_soal,
        nilai_terbaik_latihan=ringkas.nilai_terbaik,
        jumlah_simulasi=paket.jumlah_soal_simulasi,
        nilai_terbaik_simulasi=ringkas.terbaik_simulasi,
        simulasi_terakhir=nilai_simulasi_terakhir(progres.sesi),
        topik_perlu_dilatih=topik_perlu_dilatih(progres.per_topik_total),
    )


def baca(kon, siswa_id: int, kini: int) -> Optional[RingkasLomba]:
    """Data kartu untuk anak ini; None bila gerbang tertutup (data Lomba tidak dibaca sama sekali)."""
    if not contest_gate.aktif_untuk(kon, siswa_id):
        return None
    ringkas = contest_anak.muat_ringkas(kon, siswa_id, kini)
    return rakit(ringkas, R.progres(kon, siswa_id, kini))


def _butir(data: RingkasLomba) -> list:
    if data.sesi_minggu_ini == 0:
        butir = [COPY_BELUM_LATIHAN]
    else:
        butir = [COPY_LATIHAN_MINGGU % data.sesi_minggu_ini]
    if data.nilai_terbaik_latihan is not None:
        butir.append(COPY_NILAI_LATIHAN % (data.nilai_terbaik_latihan, data.jumlah_latihan))
    if data.nilai_terbaik_simulasi is not None:
        butir.append(COPY_NILAI_SIMULASI % (data.nilai_terbaik_simulasi, data.jumlah_simulasi))
    if data.simulasi_terakhir is not None:
        butir.append(COPY_SIMULASI_TERAKHIR % (data.simulasi_terakhir, data.jumlah_simulasi))
    if data.topik_perlu_dilatih:
        butir.append(COPY_PERLU_DILATIH % data.topik_perlu_dilatih)
    return butir


def blok(data: RingkasLomba) -> str:
    """HTML kartu memakai kelas kartu orang tua yang sudah ada; semua teks di-escape."""
    isi = "".join(f"<li>{html.escape(teks)}</li>" for teks in _butir(data))
    hitung = f'<p class="ortu-kecil-st">{html.escape(data.hitung_mundur)}</p>' if data.hitung_mundur else ""
    return (f'<section class="ortu-kartu-st" id="{ID_KARTU}"><div class="ortu-kepala-k-st">'
            f'<h2>{html.escape(JUDUL)}</h2></div>'
            f'<p class="ortu-kecil-st">{html.escape(data.nama_lomba)}</p>{hitung}'
            f'<ul class="ortu-daftar-st">{isi}</ul></section>')


def kartu(kon, siswa_id: int, kini: int) -> str:
    """HTML kartu, atau "" bila anak tidak ditugaskan, sakelar mati, atau galat baca (halaman tetap tampil tanpa kartu)."""
    try:
        data = baca(kon, siswa_id, kini)
    except Exception as galat:  # noqa: BLE001 - kartu tambahan: galat apa pun tidak boleh menjatuhkan halaman orang tua
        _log.warning("kartu persiapan lomba dilewati: %s", type(galat).__name__)
        return ""
    return "" if data is None else blok(data)
