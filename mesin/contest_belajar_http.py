"""Rute murid Belajar jenis soal (`/murid/lomba/belajar...`), didelegasikan dari `contest_http`.

Rute: GET `/belajar` (daftar jenis), GET `/belajar/jenis?t=` (contoh), GET `/belajar/soal?t=&p=&n=` (soal), GET
`/belajar/selesai?t=&p=` (selesai), POST `/belajar/jawab` (periksa + umpan balik; soal ke-5 menulis tanda Sudah; sidik `s` yang tidak cocok dengan soal
buatan ulang = layar basi, dialihkan ke soal terkini tanpa menilai dan tanpa tulis).
`contest_http` sudah menjalankan gerbang Mode Lomba (`contest_gate.aktif_untuk`), transaksi POST, dan CSRF asal-sama di `web.py`;
modul ini menambah: sakelar `lomba_belajar_aktif`, paket event anak, `t` anggota pool bank event anak, lalu tolak bila ada
sesi Latihan/Simulasi/Fokus yang berjalan (alih ke `/murid/lomba`). Semua kegagalan gerbang dan parameter = `TidakAda`
(404 identik dengan rute tak dikenal, tanpa tulis). Parameter dipakai ketat: `t` id jenis di pool, `p` 0-99, `n` 1-5.
`siswa_id` selalu dari sesi murid (argumen), tidak pernah dari isian. Satu-satunya tulis: tanda Sudah (`contest_belajar_selesai`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Optional, Sequence, Tuple

import contest_anak
import contest_bank
import contest_belajar as B
import contest_belajar_pages as BP
import contest_belajar_selesai as BS
import contest_contoh as CC
import contest_core as C
import contest_event
import contest_pages as P
import contest_paket as PK
import contest_store as K
import lomba_video
import pengaturan_les

_POLA_PUTARAN = re.compile(r"[0-9]{1,2}")
_POLA_NOMOR = re.compile(r"[1-9]")
_POLA_SIDIK = re.compile(rf"[0-9a-f]{{{B.PANJANG_SIDIK}}}")
_GET_DAFTAR, _GET_JENIS, _GET_SOAL, _GET_SELESAI, _POST_JAWAB = "daftar", "jenis", "soal", "selesai", "jawab"
_SUB_GET = {(): _GET_DAFTAR, ("jenis",): _GET_JENIS, ("soal",): _GET_SOAL, ("selesai",): _GET_SELESAI}
_SUB_POST = {("jawab",): _POST_JAWAB}


class TidakAda(Exception):
    """Rute dikenal tetapi gerbang atau parameter tidak sah; dijawab 404 yang sama dengan jalur tak dikenal."""


@dataclass(frozen=True)
class Jawaban:
    """Keputusan respons: halaman (`isi`, `kode`) atau alihan 303 (`tujuan`)."""

    kode: int = 200
    isi: bytes = b""
    tujuan: Optional[str] = None


@dataclass(frozen=True)
class _Konteks:
    paket: PK.PaketLomba
    pool: Dict[str, C.Template]


def kenali(sisa: Sequence[str], method: str) -> Optional[str]:
    """Nama rute untuk bagian jalur setelah `/murid/lomba/belajar`; None bila bukan rute Belajar."""
    peta = _SUB_GET if method == "GET" else _SUB_POST
    return peta.get(tuple(sisa))


def _sakelar_hidup(kon) -> bool:
    return bool(pengaturan_les.semua(kon)[B.KUNCI_SAKELAR])


def _konteks(kon, siswa_id: int) -> _Konteks:
    """Sakelar hidup + paket event anak + pool bank event; TidakAda bila salah satunya tidak ada. Hanya membaca."""
    if not _sakelar_hidup(kon):
        raise TidakAda(B.KUNCI_SAKELAR)
    paket = contest_anak.paket_untuk_anak(kon, siswa_id)
    if paket is None:
        raise TidakAda(siswa_id)
    pool = contest_bank.pool(contest_event.bank(kon, paket.id))
    return _Konteks(paket, {template.id: template for template in pool})


def tersedia(kon, siswa_id: int, sekarang: int) -> bool:
    """Tombol U1 tampil hanya bila rute-rute ini tidak akan menjawab 404 atau alihan: predikat yang sama dengan gerbang."""
    try:
        _konteks(kon, siswa_id)
    except TidakAda:
        return False
    return not _ada_sesi_berjalan(kon, siswa_id, sekarang)


def _ada_sesi_berjalan(kon, siswa_id: int, sekarang: int) -> bool:
    """Sesi Latihan/Simulasi/Fokus berjalan di event mana pun (sesi yang batasnya lewat ditutup dulu)."""
    return K.sesi_berjalan(kon, siswa_id, sekarang) is not None


def _tunggal(pasangan: Dict[str, list], nama: str) -> Optional[str]:
    nilai = pasangan.get(nama)
    if nilai is None:
        return None
    if len(nilai) != 1:
        raise TidakAda(nama)
    return nilai[0]


def _jenis(konteks: _Konteks, mentah: Optional[str]) -> C.Template:
    template = None if mentah is None else konteks.pool.get(mentah)
    if template is None:
        raise TidakAda(mentah)
    return template


def _putaran(mentah: Optional[str]) -> int:
    if mentah is None or _POLA_PUTARAN.fullmatch(mentah) is None:
        raise TidakAda(mentah)
    nilai = int(mentah)
    if nilai > B.MAKS_PUTARAN:
        raise TidakAda(mentah)
    return nilai


def _nomor(mentah: Optional[str]) -> int:
    if mentah is None or _POLA_NOMOR.fullmatch(mentah) is None:
        raise TidakAda(mentah)
    nomor = int(mentah)
    if nomor > B.JUMLAH_SOAL:
        raise TidakAda(mentah)
    return nomor


def _halaman(isi: bytes, kode: int = 200) -> Jawaban:
    return Jawaban(kode=kode, isi=isi)


def _alihkan(tujuan: str) -> Jawaban:
    return Jawaban(kode=303, tujuan=tujuan)


def layani_get(kon, siswa_id: int, rute: str, pasangan: Dict[str, list], sekarang: int) -> Jawaban:
    """GET rute Belajar; pemanggil (`contest_http`) sudah meloloskan gerbang Mode Lomba."""
    konteks = _konteks(kon, siswa_id)
    parameter = _parameter_get(konteks, rute, pasangan)
    if _ada_sesi_berjalan(kon, siswa_id, sekarang):
        return _alihkan(P.ALAMAT_AWAL)
    if rute == _GET_DAFTAR:
        return _halaman(BP.halaman_daftar(B.urut_jenis(tuple(konteks.pool.values())),
                                          BS.sudah(kon, siswa_id, konteks.paket.id)))
    template, putaran, nomor = parameter
    if rute == _GET_SELESAI:
        return _halaman(BP.halaman_selesai(template, putaran))
    hari = CC.hari_contoh(sekarang)
    if rute == _GET_JENIS:
        return _halaman(_layani_contoh(kon, siswa_id, template, hari))
    return _layani_soal(kon, siswa_id, template, putaran, nomor, hari)


def _parameter_get(konteks: _Konteks, rute: str, pasangan: Dict[str, list]) -> Tuple[Optional[C.Template], int, int]:
    """(jenis, putaran, nomor) yang dibutuhkan rute, divalidasi ketat; rute daftar tidak butuh apa pun."""
    if rute == _GET_DAFTAR:
        return None, 0, 0
    template = _jenis(konteks, _tunggal(pasangan, "t"))
    if rute == _GET_JENIS:
        return template, 0, 0
    putaran = _putaran(_tunggal(pasangan, "p"))
    nomor = _nomor(_tunggal(pasangan, "n")) if rute == _GET_SOAL else 0
    return template, putaran, nomor


def _layani_contoh(kon, siswa_id: int, template: C.Template, hari: int) -> bytes:
    siap = B.siapkan_jenis(kon, siswa_id, template, hari)
    bisa_mulai = B.rakit_putaran(template, siswa_id, hari, 0, siap.larangan) is not None
    video_id = lomba_video.video_untuk(lomba_video.peta(kon), template.id)     # satu SELECT; galat = tanpa video
    return BP.halaman_contoh(template, siap.contoh, bisa_mulai, video_id)


def _rakit(kon, siswa_id: int, template: C.Template, putaran: int, hari: int) -> Optional[tuple]:
    siap = B.siapkan_jenis(kon, siswa_id, template, hari)
    return B.rakit_putaran(template, siswa_id, hari, putaran, siap.larangan)


def _layani_soal(kon, siswa_id: int, template: C.Template, putaran: int, nomor: int, hari: int) -> Jawaban:
    butir = _rakit(kon, siswa_id, template, putaran, hari)
    if butir is None:                       # jenis tak bisa dirakit: kembali ke daftar, bukan galat
        return _alihkan(BP.ALAMAT_DAFTAR)
    return _halaman(BP.halaman_soal(template, putaran, butir[nomor - 1]))


def layani_post(kon, siswa_id: int, isian: Dict[str, str], sekarang: int) -> Jawaban:
    """POST jawab: periksa terhadap soal yang DIBUAT ULANG server; soal ke-5 yang sah menulis tanda Sudah (idempoten)."""
    konteks = _konteks(kon, siswa_id)
    template = _jenis(konteks, isian.get("t"))
    putaran = _putaran(isian.get("p"))
    nomor = _nomor(isian.get("n"))
    jawaban = isian.get("jawaban")
    sidik = isian.get("s")
    if jawaban is None or sidik is None or _POLA_SIDIK.fullmatch(sidik) is None:
        raise TidakAda("jawaban")
    if _ada_sesi_berjalan(kon, siswa_id, sekarang):
        return _alihkan(P.ALAMAT_AWAL)
    butir = _rakit(kon, siswa_id, template, putaran, CC.hari_contoh(sekarang))
    if butir is None:
        return _alihkan(BP.ALAMAT_DAFTAR)
    soal = butir[nomor - 1]
    if sidik != B.sidik(soal):              # layar basi (hari berganti / soal tersimpan bertambah): tampilkan soal terkini
        return _alihkan(BP.alamat_soal(template.id, putaran, nomor))
    nilai = B.periksa(soal, jawaban)
    if not nilai.sah:
        return _jawaban_tidak_sah(template, putaran, soal, jawaban)
    if nomor == B.JUMLAH_SOAL:
        BS.tandai(kon, siswa_id, konteks.paket.id, template.id, sekarang)
    return _halaman(BP.halaman_umpan(template, putaran, soal, nilai.benar))


def _jawaban_tidak_sah(template: C.Template, putaran: int, soal: B.SoalBelajar, jawaban: str) -> Jawaban:
    """Huruf di luar pilihan = rute rusak (404); ketikan isian bukan angka = soal yang sama dengan pesan, tanpa tulis."""
    if soal.soal.jenis == C.JENIS_PG:
        raise TidakAda("pilihan")
    teks = jawaban if len(jawaban) <= P.MAKS_ISI_GALAT and jawaban.isprintable() else ""
    return _halaman(BP.halaman_soal(template, putaran, soal, galat=True, isi_galat=teks))
