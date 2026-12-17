"""Ringkasan Latihan Lomba untuk sisi anak: sesi berjalan, riwayat, nilai terbaik, target harian, banding.

Menggabungkan `contest_store` (sesi berjalan, jawaban terisi) dan `contest_results.riwayat_sesi` (nilai sesi
selesai) menjadi data siap tampil untuk halaman awal, hasil, dan kartu beranda. Semua dibatasi ke satu
`siswa_id`. Sesi "asal kumpul" (`contest_paket.asal_kumpul`) tetap tampil di riwayat, tetapi tidak ikut nilai
terbaik, nilai terakhir, banding "naik/turun", maupun hitungan target harian.

Dua mode: nilai terbaik dan banding dipisah per mode (Latihan dari 10, Simulasi dari 35); satu Simulasi sah dihitung
satu sesi untuk target harian. Penyebut nilai selalu dari sesi itu sendiri, bukan dari paket.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from typing import AbstractSet, FrozenSet, Optional, Sequence, Tuple

import contest_assignment_store as AS
import contest_event as CE
import contest_fokus as CF
import contest_paket as PK
import contest_results as R
import contest_store as K
import pengaturan_les

BATAS_RIWAYAT_TAMPIL = 5


class PaketTidakAda(LookupError):
    """Anak tanpa penugasan, atau event penugasannya tidak terbaca: pemanggil menjawab 404 yang sama."""


@dataclass(frozen=True)
class RingkasAnak:
    paket: PK.PaketLomba
    berjalan: Optional[K.SesiRingkas]
    sisa_detik: int
    terisi: FrozenSet[int]               # nomor terisi pada sesi berjalan (kosong bila tak ada sesi)
    nomor_lanjut: int                    # soal kosong pertama (atau 1 bila semua terisi / tanpa sesi)
    riwayat: Tuple[R.RingkasSesi, ...]   # sesi selesai terbaru dulu, termasuk asal kumpul
    nilai_terbaik: Optional[int]         # Latihan sah terbaik (dari 10)
    nilai_terakhir: Optional[int]        # sesi sah terakhir, mode apa pun
    selesai_hari_ini: int
    hitung_mundur: str
    sekarang: int
    terbaik_simulasi: Optional[int] = None       # Simulasi sah terbaik (dari 35)
    jumlah_terakhir: Optional[int] = None        # banyak soal sesi sah terakhir (penyebut nilai_terakhir)


def nomor_kosong_pertama(terisi: AbstractSet[int], jumlah: int = K.NOMOR_TERAKHIR) -> int:
    """Soal kosong dengan nomor terkecil di antara `jumlah` soal sesi; 1 bila semua terisi."""
    return next((n for n in range(K.NOMOR_PERTAMA, jumlah + 1) if n not in terisi), K.NOMOR_PERTAMA)


def nomor_kosong_berikutnya(terisi: AbstractSet[int], nomor: int, jumlah: int = K.NOMOR_TERAKHIR) -> Optional[int]:
    """Soal kosong berikutnya setelah `nomor` secara siklis (n+1..akhir lalu awal..n-1); None bila tak ada."""
    total = jumlah
    for langkah in range(1, total):
        calon = (nomor - 1 + langkah) % total + 1
        if calon not in terisi:
            return calon
    return None


def _saring_sah(kon, siswa_id: int, semua: Sequence[R.RingkasSesi]) -> Tuple[R.RingkasSesi, ...]:
    """Sesi sah (bukan asal kumpul); penanda dihitung `contest_results` dengan aturan `contest_paket`."""
    return tuple(s for s in semua if not s.asal_kumpul)


def sesi_sah(kon, siswa_id: int, sekarang: int, paket_id: Optional[str] = None) -> Tuple[R.RingkasSesi, ...]:
    """Sesi selesai yang bukan asal kumpul, dari yang terlama; `paket_id` membatasi ke satu event (None = semua)."""
    return _saring_sah(kon, siswa_id, R.riwayat_sesi(kon, siswa_id, sekarang, paket_id=paket_id))


def _selesai_hari_ini(sah: Sequence[R.RingkasSesi], sekarang: int) -> int:
    awal = PK.awal_hari_wib(sekarang)
    return sum(1 for s in sah if s.mulai_epoch >= awal)


def _dengan_penugasan(paket: PK.PaketLomba, penugasan: AS.Penugasan) -> PK.PaketLomba:
    """Paket dengan target harian, hitung mundur, dan durasi dari penugasan Guru bila diisi (None = ikut event).

    Nama dan tanggal SELALU dari event (`lomba_event`); kolom tanggal/nama per anak tidak dipakai di sini.
    Salinan baru lewat `dataclasses.replace` (paket tidak dimutasi); tanpa nilai khusus mengembalikan `paket` itu.
    """
    ubah = {}
    if penugasan.target_harian is not None:
        ubah["target_harian"] = penugasan.target_harian
    if penugasan.tampil_hitung_mundur is not None:
        ubah["tampil_hitung_mundur"] = penugasan.tampil_hitung_mundur
    if penugasan.durasi_latihan_detik is not None:
        ubah["durasi_detik"] = penugasan.durasi_latihan_detik
    if penugasan.durasi_simulasi_detik is not None:
        ubah["durasi_simulasi_detik"] = penugasan.durasi_simulasi_detik
    return dataclasses.replace(paket, **ubah) if ubah else paket


def paket_untuk_anak(kon, siswa_id: int) -> Optional[PK.PaketLomba]:
    """Paket event penugasan anak; None bila anak tanpa penugasan atau event-nya tidak terbaca (tutup akses)."""
    return _paket_dari_penugasan(kon, AS.ambil(kon, siswa_id))


def fokus_tersedia(kon, siswa_id: int, sekarang: int) -> Optional[Tuple[PK.PaketLomba, Tuple[str, ...]]]:
    """(paket, jenis) Latihan Fokus anak ini; None bila tidak tersedia. Satu sumber untuk gerbang rute Fokus anak
    (`contest_http._fokus_tersedia`, 404 identik) dan tombol "Mulai Latihan Fokus" di kartu orang tua.

    Hanya membaca: sakelar `lomba_fokus_aktif` mati, anak tanpa paket, atau jenis yang sering salah kurang dari
    `CF.MIN_JENIS_FOKUS` berarti None; tidak ada yang ditulis.
    """
    if not pengaturan_les.semua(kon)[CF.KUNCI_SAKELAR]:
        return None
    paket = paket_untuk_anak(kon, siswa_id)
    if paket is None:
        return None
    jenis = R.jenis_untuk_fokus(kon, siswa_id, sekarang, paket_id=paket.id, baca_saja=True)
    return (paket, jenis) if jenis else None


def paket_untuk_event(kon, siswa_id: int, paket_id: str) -> Optional[PK.PaketLomba]:
    """Paket event `paket_id` dengan penugasan anak ke event itu, bukan penugasan terpilih (Lomba guru per event)."""
    return _paket_dari_penugasan(kon, AS.ambil_event(kon, siswa_id, paket_id))


def _paket_dari_penugasan(kon, penugasan: Optional[AS.Penugasan]) -> Optional[PK.PaketLomba]:
    if penugasan is None:
        return None
    paket = CE.muat(kon, penugasan.paket_id)
    return None if paket is None else _dengan_penugasan(paket, penugasan)


def muat_ringkas(kon, siswa_id: int, sekarang: int, *, baca_saja: bool = False) -> RingkasAnak:
    """Data awal anak; menutup sesi yang batasnya lewat (lewat `sesi_berjalan`) sebelum membaca riwayat.

    `baca_saja=True` (jalur tautan tanpa tulis): tidak menutup sesi, `berjalan` selalu None, dan riwayat dibaca dengan
    `R.riwayat_sesi(baca_saja=True)`. Hanya untuk pembaca yang tidak memakai sesi berjalan (kartu Persiapan lomba).

    Riwayat, nilai, target, dan sesi berjalan hanya dari event penugasan terpilih (`paket.id`): sesi berjalan event lain
    tidak tampil sebagai "Lanjutkan" dan tidak ditutup di sini (baca tanpa efek); ia dikumpulkan saat anak menekan Mulai.
    Tanpa penugasan yang event-nya terbaca -> `PaketTidakAda`. Pemanggil wajib lolos gerbang lebih dulu.
    """
    paket = paket_untuk_anak(kon, siswa_id)
    if paket is None:
        raise PaketTidakAda(siswa_id)
    berjalan = None if baca_saja else K.sesi_berjalan_event(kon, siswa_id, sekarang, paket.id)
    terisi = K.nomor_terjawab(kon, siswa_id, berjalan.id) if berjalan else frozenset()
    semua = R.riwayat_sesi(kon, siswa_id, sekarang, baca_saja=baca_saja, paket_id=paket.id)
    sah = _saring_sah(kon, siswa_id, semua)
    return RingkasAnak(
        paket=paket, berjalan=berjalan, sisa_detik=berjalan.sisa_detik(sekarang) if berjalan else 0,
        terisi=terisi, nomor_lanjut=nomor_kosong_pertama(terisi, berjalan.jumlah_soal if berjalan else 1),
        riwayat=tuple(reversed(semua[-BATAS_RIWAYAT_TAMPIL:])),
        nilai_terbaik=_terbaik(sah, PK.MODE_LATIHAN),
        nilai_terakhir=sah[-1].nilai if sah else None,
        selesai_hari_ini=_selesai_hari_ini(sah, sekarang),
        hitung_mundur=PK.teks_hitung_mundur(paket, sekarang), sekarang=sekarang,
        terbaik_simulasi=_terbaik(sah, PK.MODE_SIMULASI),
        jumlah_terakhir=sah[-1].jumlah_soal if sah else None)


def _terbaik(sah: Sequence[R.RingkasSesi], mode: str) -> Optional[int]:
    return max((s.nilai for s in sah if s.mode == mode and not s.fokus), default=None)


def _paket_id_sesi(kon, siswa_id: int, sesi_id: int) -> Optional[str]:
    """`lomba_sesi.paket_id` sesi milik anak ini; None bila sesi tidak ada atau bukan milik anak itu."""
    baris = kon.execute("SELECT paket_id FROM lomba_sesi WHERE id = ? AND siswa_id = ?",
                        (sesi_id, siswa_id)).fetchone()
    return None if baris is None else baris["paket_id"]


def _sesi_ini(
    kon, siswa_id: int, sesi_id: int, sekarang: int
) -> Tuple[Tuple[R.RingkasSesi, ...], Optional[R.RingkasSesi]]:
    """Sesi sah di event yang SAMA dengan sesi `sesi_id`, beserta sesi itu; None bila asal kumpul atau tidak ada.

    Pembanding Hasil memakai event sesi itu sendiri, bukan event penugasan terpilih, supaya banding tidak lintas event.
    """
    paket_id = _paket_id_sesi(kon, siswa_id, sesi_id)
    if paket_id is None:
        return (), None
    sah = sesi_sah(kon, siswa_id, sekarang, paket_id=paket_id)
    return sah, next((s for s in sah if s.sesi_id == sesi_id), None)


def nilai_sebelumnya(kon, siswa_id: int, sesi_id: int, sekarang: int) -> Optional[int]:
    """Nilai sesi sah SEBELUMNYA dengan mode yang sama; None bila sesi ini asal kumpul atau tak ada pendahulu."""
    sah, ini = _sesi_ini(kon, siswa_id, sesi_id, sekarang)
    if ini is None or ini.fokus:
        return None
    sebelum = [s for s in sah if s.sesi_id < sesi_id and s.mode == ini.mode and not s.fokus]
    return sebelum[-1].nilai if sebelum else None


def sesi_terbaik(kon, siswa_id: int, sesi_id: int, sekarang: int) -> bool:
    """True bila sesi sah ini setara nilai terbaik sah untuk modenya (seri dihitung terbaik); asal kumpul dan Fokus tidak."""
    sah, ini = _sesi_ini(kon, siswa_id, sesi_id, sekarang)
    return ini is not None and not ini.fokus and ini.nilai == _terbaik(sah, ini.mode)


_KATA_BANDING = {PK.MODE_LATIHAN: "latihan", PK.MODE_SIMULASI: "simulasi"}


def kalimat_banding(nilai: int, sebelumnya: Optional[int], mode: str = PK.MODE_LATIHAN) -> str:
    """"Naik 2 dari latihan sebelumnya" ("... simulasi sebelumnya" untuk Simulasi); kosong bila tak ada pembanding."""
    if sebelumnya is None:
        return ""
    kata = _KATA_BANDING.get(mode, "latihan")
    selisih = nilai - sebelumnya
    if selisih > 0:
        return f"Naik {selisih} dari {kata} sebelumnya"
    if selisih < 0:
        return f"Turun {-selisih} dari {kata} sebelumnya"
    return f"Sama dengan {kata} sebelumnya"

