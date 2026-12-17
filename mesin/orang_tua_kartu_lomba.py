"""Kartu "Persiapan lomba" di halaman orang tua: ringkasan Latihan Lomba anak yang Mode Lomba-nya aktif.

Tampil hanya bila gerbang `contest_gate.aktif_untuk` hidup (sakelar `OSN_LOMBA`, penugasan aktif, dan event
berstatus aktif); selain itu `kartu` mengembalikan "" tanpa membaca data Lomba. Isi: nama event, tanggal ("Sabtu,
12 Des"), chip hitung mundur ("N hari lagi"), latihan minggu ini ("x/y"), nilai terbaik Latihan, simulasi terakhir, dan topik yang
paling perlu dilatih. Nilai terbaik Simulasi tidak ditampilkan di kartu ini.

Tidak pernah memuat soal, kunci, jawaban benar, pembahasan, malrule, kode diagnosis, atau kontak. Galat baca
menghasilkan "" (fail-closed); hanya jenis galatnya yang dicatat.
Blok contoh bisa memuat tombol salin pertanyaan di balik sakelar `ortu_bantu_ai_aktif` (lihat `orang_tua_bantu_ai`) dan,
tanpa sakelar (gerbangnya ada-tidaknya link), tombol "Tonton caranya" bila jenis itu punya video di peta `video`
(template_id -> id video, dibaca pemanggil; Tahap 2, `lomba_video_pemutar`), sebelum tombol salin.

Tombol "Mulai Latihan Fokus" (tautan GET ke `contest_pages.ALAMAT_FOKUS`) tampil di bawah daftar Sering salah hanya di akun anak
dan hanya bila `contest_anak.fokus_tersedia` (gerbang yang sama dengan rute Fokus anak); jalur tautan tidak pernah memuatnya.

Jalur tautan (baca saja, `baca_saja=True`) tidak menulis: `contest_anak.muat_ringkas` dan `contest_results.riwayat_sesi`
dibaca tanpa UPDATE; sesi berjalan yang batasnya sudah lewat dihitung selesai di memori, sama dengan hasil penulisan.

Bagian "Hasil lomba" (7f, `kartu_hasil`) adalah bagian terpisah: memuat hasil resmi yang dicatat Guru (nama event
lengkap, tanggal, hasil, catatan Guru). Gerbangnya hanya sakelar `OSN_LOMBA` dan keberadaan baris, tidak
penugasan atau status event, supaya hasil tetap terlihat setelah event diarsip. Dipakai akun murid dan jalur
tautan (baca saja); gerbang PIN tirai dijalankan pemanggil sebelum kartu dibentuk.
"""
from __future__ import annotations

import datetime
import html
import logging
import sqlite3
import time
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

import contest_anak
import contest_contoh as CC
import contest_core as C
import contest_event as CE
import contest_gate
import contest_pages as P
import contest_paket as PK
import contest_results as R
import lomba_hasil_resmi as hasil_resmi
import lomba_video_pemutar as LVP
import orang_tua_bantu_ai as BA
from contest_format import OFFSET_WIB_DETIK, tanggal_panjang

_log = logging.getLogger(__name__)

WIB = datetime.timezone(datetime.timedelta(seconds=OFFSET_WIB_DETIK))
ID_KARTU = "ortu-persiapan-lomba"
JUDUL = "Persiapan lomba"
COPY_HARI_H = "Hari ini"
COPY_HARI_LAGI = "%d hari lagi"
COPY_LATIHAN_TARGET = "%d/%d latihan minggu ini"
COPY_LATIHAN_TANPA_TARGET = "%d latihan minggu ini"
COPY_NILAI_LATIHAN = "Nilai terbaik Latihan: %d/%d"
COPY_SIMULASI_TERAKHIR = "Simulasi terakhir: %d/%d"
COPY_PERLU_DILATIH = "Paling perlu dilatih: %s"
JUMLAH_SERING_SALAH = 3                 # kartu menampilkan tiga jenis yang paling sering salah
COPY_SERING_SALAH = "Sering salah"
COPY_SALAH_DARI = "salah %d dari %d"
COPY_LIHAT_CONTOH = "Lihat contoh"
COPY_JAWABAN_CONTOH = "Jawaban: %s"
COPY_MULAI_FOKUS = "Mulai Latihan Fokus"
COPY_CATATAN_CONTOH = ("Contoh dibuat baru dengan angka acak setiap hari, bukan soal dari latihan anak. "
                       "Halaman ini juga bisa dibuka dari akun anak, kecuali dipasang PIN.")


@dataclass(frozen=True)
class JenisContoh:
    label: str                           # label ramah Guru (`contest_results.label_jenis`), bukan id template
    topik: str                           # label topik jenis itu (kecil di bawah label, ikut mockup)
    salah: int                           # salah dalam jendela percobaan terakhir
    total: int                           # banyak percobaan dalam jendela itu
    soal: Optional[C.SoalLomba]          # contoh baru; None bila tidak bisa dibuat (kartu tetap menampilkan label)
    template_id: str = ""                # kunci peta video; tidak pernah ditampilkan


@dataclass(frozen=True)
class RingkasLomba:
    nama_lomba: str                      # nama EVENT (`lomba_event.nama`)
    tanggal: str                         # "Sabtu, 12 Des" atau "" bila event tanpa tanggal
    hitung_mundur: str                   # chip: "N hari lagi" / "Hari ini" atau "" bila tidak tampil
    sesi_minggu_ini: int
    target_minggu_ini: Optional[int]     # penyebut "x/y"; None bila target harian 0
    nilai_terbaik_latihan: Optional[int]
    jumlah_latihan: int
    simulasi_terakhir: Optional[int]
    jumlah_simulasi: int
    topik_perlu_dilatih: Optional[str]
    sering_salah: Tuple[JenisContoh, ...] = ()
    fokus_tersedia: bool = False         # tombol "Mulai Latihan Fokus" tampil; selalu False di jalur tautan (tanpa sesi anak)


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


def target_minggu_ini(target_harian: int, kini: int) -> Optional[int]:
    """Penyebut "x/y": target harian dikali hari ke-berapa minggu ini (Senin = 1). None bila target 0.

    Target minimal 1 otomatis memberi penyebut minimal 1 pada hari apa pun.
    """
    if target_harian <= 0:
        return None
    hari_ke = datetime.datetime.fromtimestamp(kini, tz=WIB).isoweekday()
    return target_harian * hari_ke


def chip_hari_lagi(paket: PK.PaketLomba, kini: int) -> str:
    """"N hari lagi", "Hari ini", atau "" bila hitung mundur dimatikan, tanpa tanggal, atau tanggal sudah lewat."""
    if not paket.tampil_hitung_mundur:
        return ""
    hari = PK.hari_menuju_lomba(paket, kini)
    if hari is None or hari < 0:
        return ""
    return COPY_HARI_H if hari == 0 else COPY_HARI_LAGI % hari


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


def rakit(ringkas: contest_anak.RingkasAnak, progres: R.Progres, kini: int,
          sering: Tuple[JenisContoh, ...] = (), fokus_tersedia: bool = False) -> RingkasLomba:
    """Gabungkan ringkasan anak dan progres (keduanya baca-saja) menjadi data kartu; tanpa akses DB."""
    paket = ringkas.paket
    return RingkasLomba(
        nama_lomba=paket.nama,
        tanggal=CE.tanggal_teks(paket),
        hitung_mundur=chip_hari_lagi(paket, kini),
        sesi_minggu_ini=sesi_sah_minggu_ini(progres.sesi, kini),
        target_minggu_ini=target_minggu_ini(paket.target_harian, kini),
        nilai_terbaik_latihan=ringkas.nilai_terbaik,
        jumlah_latihan=paket.jumlah_soal,
        simulasi_terakhir=nilai_simulasi_terakhir(progres.sesi),
        jumlah_simulasi=paket.jumlah_soal_simulasi,
        topik_perlu_dilatih=topik_perlu_dilatih(progres.per_topik_total),
        sering_salah=sering,
        fokus_tersedia=fokus_tersedia,
    )


def baca(kon, siswa_id: int, kini: int, *, baca_saja: bool = False) -> Optional[RingkasLomba]:
    """Data kartu untuk anak ini; None bila gerbang tertutup (data Lomba tidak dibaca sama sekali).

    `baca_saja=True` (jalur tautan): seluruh pembacaan tanpa tulis, lihat `contest_anak.muat_ringkas`.
    Semua angka hanya dari sesi event penugasan terpilih anak (`ringkas.paket.id`); event lama yang diarsipkan tidak ikut.
    """
    if not contest_gate.aktif_untuk(kon, siswa_id):
        return None
    ringkas = contest_anak.muat_ringkas(kon, siswa_id, kini, baca_saja=baca_saja)
    progres = R.progres(kon, siswa_id, kini, baca_saja=baca_saja, paket_id=ringkas.paket.id)
    sering = _sering_salah(kon, siswa_id, kini, ringkas.paket.id, baca_saja)
    fokus = _fokus_tersedia(kon, siswa_id, kini) if sering and not baca_saja else False
    return rakit(ringkas, progres, kini, sering, fokus)


def _fokus_tersedia(kon, siswa_id: int, kini: int) -> bool:
    """Latihan Fokus tersedia untuk anak ini (gerbang yang sama dengan rute anak, `contest_anak.fokus_tersedia`).

    Fail-closed: galat baca berarti tombol tidak tampil, kartu tetap; hanya jenis galatnya yang dicatat.
    """
    try:
        return contest_anak.fokus_tersedia(kon, siswa_id, kini) is not None
    except Exception as galat:  # noqa: BLE001 - tombol tambahan: galat apa pun tidak boleh menjatuhkan kartu
        _log.warning("tombol Latihan Fokus di kartu lomba dilewati: %s", type(galat).__name__)
        return False


def _sering_salah(kon, siswa_id: int, kini: int, paket_id: str, baca_saja: bool) -> Tuple[JenisContoh, ...]:
    """Tiga jenis yang paling sering salah beserta contoh baru per jenis; tanpa tulis bila `baca_saja`."""
    jenis = R.jenis_sering_salah(kon, siswa_id, kini, JUMLAH_SERING_SALAH, paket_id=paket_id, baca_saja=baca_saja)
    contoh = CC.contoh_anak(kon, siswa_id, [j.template_id for j in jenis], kini)
    return tuple(JenisContoh(j.label, CC.topik_jenis(j.template_id), j.salah, j.total, contoh[j.template_id], j.template_id)
                 for j in jenis)


def _butir(data: RingkasLomba) -> list:
    if data.target_minggu_ini is None:
        butir = [COPY_LATIHAN_TANPA_TARGET % data.sesi_minggu_ini]
    else:
        butir = [COPY_LATIHAN_TARGET % (data.sesi_minggu_ini, data.target_minggu_ini)]
    if data.nilai_terbaik_latihan is not None:
        butir.append(COPY_NILAI_LATIHAN % (data.nilai_terbaik_latihan, data.jumlah_latihan))
    if data.simulasi_terakhir is not None:
        butir.append(COPY_SIMULASI_TERAKHIR % (data.simulasi_terakhir, data.jumlah_simulasi))
    if data.topik_perlu_dilatih:
        butir.append(COPY_PERLU_DILATIH % data.topik_perlu_dilatih)
    return butir


def _baris_info(data: RingkasLomba) -> str:
    """Tanggal dan chip hitung mundur dalam satu baris; kosong bila tak ada isinya."""
    tanggal = f"<span>{html.escape(data.tanggal)}</span>" if data.tanggal else ""
    chip = (f'<span class="ceria-lencana ceria-lencana-hijau">{html.escape(data.hitung_mundur)}</span>'
            if data.hitung_mundur else "")
    return f'<p class="ortu-kecil-st">{tanggal} {chip}</p>' if (tanggal or chip) else ""


def blok(data: RingkasLomba, kelas: Optional[int] = None, bantu_ai: bool = False,
         video: Optional[Mapping[str, str]] = None) -> str:
    """HTML kartu memakai kelas kartu orang tua yang sudah ada; semua teks di-escape."""
    isi = "".join(f"<li>{html.escape(teks)}</li>" for teks in _butir(data))
    return (f'<section class="ortu-kartu-st" id="{ID_KARTU}"><div class="ortu-kepala-k-st">'
            f'<h2>{html.escape(JUDUL)}</h2></div>'
            f'<p class="ortu-kecil-st">{html.escape(data.nama_lomba)}</p>{_baris_info(data)}'
            f'<ul class="ortu-daftar-st">{isi}</ul>{_blok_sering(data.sering_salah, kelas, bantu_ai, video, data.fokus_tersedia)}</section>')


def _blok_sering(sering: Tuple[JenisContoh, ...], kelas: Optional[int] = None, bantu_ai: bool = False,
                 video: Optional[Mapping[str, str]] = None, fokus_tersedia: bool = False) -> str:
    """Judul "Sering salah", daftar jenis (label, topik, salah x dari y, contoh), tombol Latihan Fokus bila tersedia,
    dan satu catatan bila ada contoh."""
    if not sering:
        return ""
    butir = "".join(
        f'<li><span>{html.escape(j.label)}{_topik(j.topik)}</span> <span class="ortu-kecil-st">'
        f'{html.escape(COPY_SALAH_DARI % (j.salah, j.total))}</span>{_blok_contoh(j, kelas, bantu_ai, video)}</li>'
        for j in sering)
    catatan = (f'<p class="ortu-kecil-st ortu-contoh-cat">{html.escape(COPY_CATATAN_CONTOH)}</p>'
               if any(j.soal is not None for j in sering) else "")
    return (f'<h3 class="ortu-kecil-st">{html.escape(COPY_SERING_SALAH)}</h3>'
            f'<ul class="ortu-daftar-st">{butir}</ul>{_tombol_fokus(fokus_tersedia)}{catatan}')


def _tombol_fokus(fokus_tersedia: bool) -> str:
    """Tautan GET ke pengantar Latihan Fokus anak (bukan form, tanpa JS); "" bila Fokus tidak tersedia."""
    if not fokus_tersedia:
        return ""
    return f'<a class="ortu-tombol-st ortu-fokus-mulai" href="{html.escape(P.ALAMAT_FOKUS)}">{html.escape(COPY_MULAI_FOKUS)}</a>'


def _topik(topik: str) -> str:
    return f'<small>{html.escape(topik)}</small>' if topik else ""


def _blok_contoh(jenis: JenisContoh, kelas: Optional[int] = None, bantu_ai: bool = False,
                 video: Optional[Mapping[str, str]] = None) -> str:
    """"Lihat contoh" ikut mockup: teks, gambar (svg generator, sama seperti halaman hasil), langkah, jawaban, lalu tombol
    "Tonton caranya" (bila jenis ini punya video) dan tombol salin pertanyaan (bila sakelar hidup)."""
    if jenis.soal is None:
        return ""
    soal = jenis.soal
    gambar = f'<div class="hl-gambar">{C.tanpa_atribut_data(soal.svg)}</div>' if soal.svg else ""
    langkah = "".join(f"<li>{html.escape(baris)}</li>" for baris in soal.pembahasan)
    tombol = BA.tombol(jenis.label, jenis.topik, soal, kelas) if bantu_ai else ""
    tonton = LVP.tombol(video.get(jenis.template_id, "")) if video and jenis.template_id else ""
    return (f'<details class="ortu-contoh"><summary>{html.escape(COPY_LIHAT_CONTOH)}</summary>'
            f'<p>{html.escape(soal.teks)}</p>{gambar}<ol>{langkah}</ol>'
            f'<p><strong>{html.escape(COPY_JAWABAN_CONTOH % soal.kunci)}</strong></p>{tonton}{tombol}</details>')


def kartu(kon, siswa_id: int, kini: int, *, baca_saja: bool = False, kelas: Optional[int] = None,
          bantu_ai: bool = False, video: Optional[Mapping[str, str]] = None) -> str:
    """HTML kartu, atau "" bila anak tidak ditugaskan, sakelar mati, atau galat baca (halaman tetap tampil tanpa kartu)."""
    try:
        data = baca(kon, siswa_id, kini, baca_saja=baca_saja)
    except Exception as galat:  # noqa: BLE001 - kartu tambahan: galat apa pun tidak boleh menjatuhkan halaman orang tua
        _log.warning("kartu persiapan lomba dilewati: %s", type(galat).__name__)
        return ""
    return "" if data is None else blok(data, kelas, bantu_ai, video)


# --- Hasil lomba (7f) ---------------------------------------------------------------------------

ID_HASIL = "ortu-hasil-lomba"
JUDUL_HASIL = "Hasil lomba"
COPY_ARSIP = "Arsip"


def _chip_arsip(hasil: hasil_resmi.HasilResmi) -> str:
    """Chip "Arsip" bila event sudah diarsip; kosong untuk event lain."""
    return f'<span class="ceria-lencana ceria-lencana-netral">{COPY_ARSIP}</span>' if hasil.status == CE.STATUS_ARSIP else ""


def _baris_hasil(hasil: hasil_resmi.HasilResmi, dengan_catatan: bool = True) -> str:
    """Nama event (chip Arsip bila diarsip), lalu tanggal dan hasil, catatan Guru bila ada; semua teks di-escape.

    `dengan_catatan=False` (jalur tautan WA yang bisa diteruskan): catatan Guru tidak ditampilkan.
    """
    tanggal = tanggal_panjang(hasil.tanggal) if hasil.tanggal else ""
    info = " · ".join(x for x in (tanggal, hasil_resmi.LABEL_HASIL.get(hasil.hasil, "")) if x)
    catatan = f'<p class="ortu-kecil-st">{html.escape(hasil.catatan)}</p>' if hasil.catatan and dengan_catatan else ""
    return (f'<p class="ortu-kecil-st"><strong>{html.escape(hasil.nama)}</strong>{_chip_arsip(hasil)}</p>'
            f'<p class="ortu-kecil-st">{html.escape(info)}</p>{catatan}')


def blok_hasil(hasil: Sequence[hasil_resmi.HasilResmi], dengan_catatan: bool = True) -> str:
    """HTML bagian "Hasil lomba"; "" bila belum ada hasil resmi untuk anak ini."""
    if not hasil:
        return ""
    isi = "".join(_baris_hasil(h, dengan_catatan) for h in hasil)
    return (f'<section class="ortu-kartu-st" id="{ID_HASIL}"><div class="ortu-kepala-k-st">'
            f'<h2>{html.escape(JUDUL_HASIL)}</h2></div>{isi}</section>')


def kartu_hasil(kon, siswa_id: int, *, baca_saja: bool = False) -> str:
    """HTML bagian Hasil lomba anak ini; "" bila sakelar `OSN_LOMBA` mati, belum ada hasil, atau galat baca.

    `baca_saja=True` (jalur tautan WA): tanpa catatan Guru.
    """
    if not contest_gate.aktif():
        return ""
    try:
        hasil = hasil_resmi.untuk_siswa(kon, siswa_id)
    except sqlite3.Error as galat:
        _log.warning("bagian hasil lomba dilewati: %s", type(galat).__name__)
        return ""
    return blok_hasil(hasil, dengan_catatan=not baca_saja)
