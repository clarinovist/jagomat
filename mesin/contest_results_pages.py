"""Halaman hasil rinci Latihan Lomba untuk anak, dan potongan HTML bersama dengan halaman guru.

Berbeda dari `contest_pages` (halaman SOAL yang tidak boleh memuat kunci), modul ini MENAMPILKAN jawaban
anak, jawaban benar, dan pembahasan, jadi hanya menerima `contest_results.HasilRinci` yang sudah disaring
`hasil_rinci` (menolak sesi berjalan). Label `kesalahan` pengecoh hanya tampil bila `untuk_guru=True`;
`halaman_hasil_anak` tidak pernah menyalakannya. Semua teks dari DB di-escape; hanya `svg` dan
`gambar_pilihan` (divalidasi generator soal) disisipkan sebagai markup, masing-masing sekali.
Bawaan tanpa skrip. Hanya bila pemanggil menyalakan `bantu_ai` (sakelar `ortu_bantu_ai_aktif`, dibaca di
`contest_http`), soal salah/kosong yang punya pembahasan mendapat tombol "Salin pertanyaan untuk AI" dan
`SKRIP_BANTU_AI` ditambahkan satu kali (hanya bila ada tombol sungguhan). Kartu untuk guru tidak pernah memuat tombol.
Tombol "Tonton caranya" (Tahap 2, `lomba_video_pemutar`) muncul di soal salah/kosong yang jenisnya punya video di peta
`video` (template_id -> id video, dibaca pemanggil sekali per permintaan), SESUDAH pembahasan dan SEBELUM tombol AI;
tidak pernah untuk guru atau soal benar. Tanpa tombol video sungguhan: tanpa skrip dan gaya video, halaman byte-identik.
"""
from __future__ import annotations

import html
from typing import Mapping, Optional, Sequence

import contest_chart_svg as G
import contest_core as C
import contest_format_bank as FB
import contest_komponen as KP
import contest_pages as P
import contest_paket as PK
import contest_results as R
import contest_store as K
import lomba_gelap
import lomba_video_pemutar as LVP
import orang_tua_bantu_ai as BA
from contest_format import menit_teks, persen
from contest_style import GAYA_BANTU_AI_ANAK, GAYA_HASIL, GAYA_HASIL_ANAK

BATAS_SEMANGAT_TINGGI = 80
BATAS_SEMANGAT_SEDANG = 50
_PESAN_TINGGI = "Hebat! Terus pertahankan, ya."
_PESAN_SEDANG = "Bagus! Baca pembahasan di bawah untuk soal yang belum pas."
_PESAN_RENDAH = "Tidak apa-apa. Setiap soal adalah kesempatan belajar; baca pembahasannya pelan-pelan, ya."
_STATUS_BENAR = ("hl-benar", "\u2713", "benar")
_STATUS_SALAH = ("hl-salah", "\u2717", "salah")
_STATUS_KOSONG = ("hl-kosong-jawab", "\u2013", "tidak dijawab")


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def label_topik(topik: str) -> str:
    return C.LABEL_TOPIK.get(topik, topik)


def pesan_semangat(nilai: int, jumlah: int) -> str:
    """Kalimat netral dan menyemangati menurut persen benar; tanpa label peringkat."""
    persen_benar = persen(nilai, jumlah)
    if persen_benar >= BATAS_SEMANGAT_TINGGI:
        return _PESAN_TINGGI
    return _PESAN_SEDANG if persen_benar >= BATAS_SEMANGAT_SEDANG else _PESAN_RENDAH


BINTANG = "★"
BINTANG_MAKS = 3


def _bintang_topik(nilai: R.NilaiTopik) -> str:
    """★ per topik memakai aturan bintang tugas guru (`tugas_anak_baca.jumlah_bintang`, ambang bawaan 85%/60%).

    Fungsi itu murni (tanpa baca DB). Topik tanpa soal tidak diberi bintang. Bukan diagnosis: tanpa malrule/kode.
    """
    if nilai.total < 1:
        return ""
    import tugas_anak_baca
    jumlah = tugas_anak_baca.jumlah_bintang(nilai.benar, nilai.total)
    return f'<span class="hl-bintang" role="img" aria-label="{jumlah} bintang">{BINTANG * jumlah}</span>'


def _bintang_aman(benar, total) -> int:
    """`jumlah_bintang` tanpa jalur galat di halaman anak: total < 1 = 0 bintang, benar dijepit ke 0..total."""
    import tugas_anak_baca
    total = int(total or 0)
    if total < 1:
        return 0
    return tugas_anak_baca.jumlah_bintang(max(0, min(int(benar or 0), total)), total)


def _bintang_tiga(jumlah: int) -> str:
    """Tiga bintang (menyala sebanyak `jumlah`), hiasan; arti angkanya dibacakan oleh pemanggil."""
    nyala = max(0, min(BINTANG_MAKS, int(jumlah)))
    return "".join(f'<span class="{"nyala" if i < nyala else "padam"}">{BINTANG}</span>' for i in range(BINTANG_MAKS))


def _ubin_topik(per_topik: Sequence[R.NilaiTopik]) -> str:
    """Ubin 2 kolom per topik untuk anak (mockup Lomba layar 3): nama + tiga bintang; angka untuk pembaca layar."""
    if not per_topik:
        return ""
    ubin = []
    for nilai in per_topik:
        jumlah = _bintang_aman(nilai.benar, nilai.total)
        ubin.append(f'<li><span class="hl-ubin-nama">{_e(label_topik(nilai.topik))}</span>'
                    f'<span class="hl-ubin-bintang" aria-hidden="true">{_bintang_tiga(jumlah)}</span>'
                    f'<span class="sr-saja">{nilai.benar} dari {nilai.total} benar, {jumlah} bintang</span></li>')
    return f'<ul class="hl-ubin-topik">{"".join(ubin)}</ul>'


def daftar_topik(per_topik: Sequence[R.NilaiTopik], tampil_persen: bool = False, tampil_bintang: bool = False) -> str:
    """Bar nilai per topik: nama, angka benar/total (opsional + persen), bintang (opsional), dan bar SVG."""
    if not per_topik:
        return ""
    baris = []
    for nilai in per_topik:
        nama = label_topik(nilai.topik)
        angka = f"{nilai.benar}/{nilai.total}" + (f" ({persen(nilai.benar, nilai.total)}%)" if tampil_persen else "")
        if tampil_bintang:
            angka += f" {_bintang_topik(nilai)}"
        bar = G.bar_persen(nilai.benar, nilai.total, f"{nama}: {nilai.benar} dari {nilai.total} benar")
        baris.append(f'<li class="hl-topik-baris"><span class="hl-topik-nama">{_e(nama)}</span>'
                     f'{bar}<span class="hl-topik-angka">{angka}</span></li>')
    return f'<ul class="hl-topik-daftar">{"".join(baris)}</ul>'


def _status(butir: R.ButirRinci) -> tuple:
    if butir.jawaban is None:
        return _STATUS_KOSONG
    return _STATUS_BENAR if butir.benar else _STATUS_SALAH


def _gambar_pilihan(butir: R.ButirRinci) -> Sequence[str]:
    return butir.gambar_pilihan or ("",) * len(butir.pilihan)


def _teks_huruf(butir: R.ButirRinci, huruf: str) -> str:
    """`B. 5` untuk pilihan bergambar hanya `B` (gambarnya tampil di daftar pilihan)."""
    if any(_gambar_pilihan(butir)):
        return _e(huruf)
    return f"{_e(huruf)}. {_e(butir.pilihan[C.huruf_pilihan(len(butir.pilihan)).index(huruf)])}"


def _jawaban_anak(butir: R.ButirRinci) -> str:
    if butir.jawaban is None:
        return "belum diisi"
    return _teks_huruf(butir, butir.jawaban) if butir.jenis == C.JENIS_PG else _e(butir.jawaban)


def _jawaban_benar(butir: R.ButirRinci) -> str:
    return _teks_huruf(butir, butir.kunci_huruf) if butir.jenis == C.JENIS_PG else _e(butir.kunci)


def _blok_pilihan(butir: R.ButirRinci, sebutan_pilihan: str) -> str:
    gambar = _gambar_pilihan(butir)
    item = []
    for i, (huruf, teks) in enumerate(zip(C.huruf_pilihan(len(butir.pilihan)), butir.pilihan)):
        dipilih, kunci = butir.jawaban == huruf, butir.kunci_huruf == huruf
        kelas = "hl-pilih" + (" hl-dipilih" if dipilih else "") + (" hl-kunci" if kunci else "")
        tanda = " \u00b7 ".join(t for t, nyala in ((sebutan_pilihan, dipilih), ("Jawaban benar", kunci)) if nyala)
        item.append(f'<li class="{kelas}"><span class="hl-huruf">{huruf}</span>'
                    f'<span class="hl-isi">{gambar[i] if gambar[i] else _e(teks)}</span>'
                    f'<span class="hl-tanda">{tanda}</span></li>')
    return f'<ul class="hl-pilihan" aria-label="Pilihan jawaban">{"".join(item)}</ul>'


def _blok_pembahasan(butir: R.ButirRinci) -> str:
    if not butir.pembahasan:
        return ""
    langkah = "".join(f"<li>{_e(baris)}</li>" for baris in butir.pembahasan)
    return f'<h4 class="hl-bahas-judul">Pembahasan</h4><ol class="hl-bahas">{langkah}</ol>'


def _tombol_ai(butir: R.ButirRinci, untuk_guru: bool, bantu_ai: bool, kelas) -> str:
    """Tombol salin pertanyaan (hanya soal salah/kosong; aturannya di `tombol_soal`); tidak pernah untuk guru."""
    if untuk_guru or not bantu_ai:
        return ""
    return BA.tombol_soal(butir, kelas)


def _tombol_video(butir: R.ButirRinci, untuk_guru: bool, video_id: str) -> str:
    """Tombol "Tonton caranya" (hanya soal salah/kosong yang jenisnya punya video); tidak pernah untuk guru."""
    if untuk_guru or butir.benar:
        return ""
    return LVP.tombol(video_id)


def kartu_soal(butir: R.ButirRinci, *, untuk_guru: bool = False, bantu_ai: bool = False, kelas=None,
               video_id: str = "") -> str:
    """Satu kartu soal: jawaban, kunci, pembahasan; label `kesalahan` hanya bila `untuk_guru`.

    `bantu_ai`/`kelas`: tombol salin pertanyaan di bawah pembahasan (lihat `_tombol_ai`); diabaikan bila `untuk_guru`.
    `video_id`: tombol "Tonton caranya" di antara pembahasan dan tombol AI (lihat `_tombol_video`); diabaikan bila
    `untuk_guru` atau soal benar.
    """
    kelas_status, tanda, teks_status = _status(butir)
    sebutan = "Jawaban anak" if untuk_guru else "Jawabanmu"
    gambar = f'<div class="hl-gambar">{butir.svg}</div>' if butir.svg else ""
    pilihan = _blok_pilihan(butir, "Pilihan anak" if untuk_guru else "Pilihanmu") if butir.jenis == C.JENIS_PG else ""
    baris = f'<p>{sebutan}: <strong>{_jawaban_anak(butir)}</strong></p>'
    if not butir.benar:
        baris += f'<p>Jawaban yang benar: <strong>{_jawaban_benar(butir)}</strong></p>'
    kesalahan = ""
    if untuk_guru and butir.kesalahan:
        kesalahan = f'<p class="hl-kesalahan">Kemungkinan kesalahan: {_e(butir.kesalahan)}</p>'
    return (
        f'<article class="hl-soal" aria-labelledby="soal-{butir.nomor}">'
        f'<h3 class="hl-judul" id="soal-{butir.nomor}"><span class="hl-nomor"><span class="hl-sr">Soal </span>'
        f'{butir.nomor}</span><span class="hl-topik">{_e(label_topik(butir.topik))}</span>'
        f'<span class="hl-status {kelas_status}"><span aria-hidden="true">{tanda}</span> {teks_status}</span></h3>'
        f'<p class="hl-teks">{_e(butir.teks)}</p>{gambar}{pilihan}'
        f'<div class="hl-jawaban">{baris}</div>{kesalahan}{_blok_pembahasan(butir)}'
        f'{_tombol_video(butir, untuk_guru, video_id)}{_tombol_ai(butir, untuk_guru, bantu_ai, kelas)}</article>')


_STATUS_PETA = {
    "benar": ("hl-benar", "\u2713", "benar"),
    "salah": ("hl-salah", "\u2717", "salah"),
    "kosong": ("hl-kosong-jawab", "\u2013", "belum diisi"),
}


def _jenis_hasil(butir: R.ButirRinci) -> str:
    if butir.jawaban is None:
        return "kosong"
    return "benar" if butir.benar else "salah"


def _peta_nomor(butir: Sequence[R.ButirRinci]) -> str:
    """Semua nomor (10 atau 35) ber-tautan ke kartu soalnya: benar hijau, salah merah, kosong putus-putus (teks sr-saja)."""
    sel = []
    for item in butir:
        kelas, tanda, kata = _STATUS_PETA[_jenis_hasil(item)]
        sel.append(f'<li><a class="peta-nomor {kelas}" href="#soal-{item.nomor}"><span>{item.nomor}</span>'
                   f'<span aria-hidden="true">{tanda}</span><span class="sr-saja"> {kata}</span></a></li>')
    return f'<nav aria-label="Peta soal"><ol class="peta">{"".join(sel)}</ol></nav>'


KALIMAT_WARNA_PETA = "Hijau benar, merah belum tepat."


def _daftar_nomor(nomor: Sequence[int]) -> str:
    """"4", "4 dan 7", atau "2, 4, dan 7" (nomor sudah urut naik)."""
    teks = [str(n) for n in nomor]
    if len(teks) <= 2:
        return " dan ".join(teks)
    return ", ".join(teks[:-1]) + ", dan " + teks[-1]


def _catatan_peta(butir: Sequence[R.ButirRinci]) -> str:
    """Keterangan warna peta; bila ada soal salah, ajakan bertanya ke guru (soal kosong tidak termasuk)."""
    catatan = f'<p class="hl-sub">{_e(KALIMAT_WARNA_PETA)}</p>'
    salah = [item.nomor for item in butir if _jenis_hasil(item) == "salah"]
    if salah:
        catatan += f'<p class="hl-sub">Soal {_daftar_nomor(salah)} bisa kamu tanyakan ke gurumu.</p>'
    return catatan


def _video_id(video: Optional[Mapping[str, str]], butir: R.ButirRinci) -> str:
    return "" if not video else video.get(butir.template_id, "")


def _daftar_kartu(butir: Sequence[R.ButirRinci], bantu_ai: bool = False, kelas=None,
                  video: Optional[Mapping[str, str]] = None) -> str:
    kartu = "".join(kartu_soal(item, bantu_ai=bantu_ai, kelas=kelas, video_id=_video_id(video, item)) for item in butir)
    return f'<div class="hl-daftar-soal">{kartu}</div>'


def _soal_lipat(butir: R.ButirRinci, bantu_ai: bool = False, kelas=None, video: Optional[Mapping[str, str]] = None) -> str:
    kata = _STATUS_PETA[_jenis_hasil(butir)][2]
    ringkas = f"Soal {butir.nomor} \u00b7 {_e(label_topik(butir.topik))} \u00b7 {kata}"
    return f'<details class="hl-lipat" open><summary>{ringkas}</summary>{_daftar_kartu([butir], bantu_ai, kelas, video)}</details>'


def _kelompok_soal(butir: Sequence[R.ButirRinci], bantu_ai: bool = False, kelas=None,
                   video: Optional[Mapping[str, str]] = None) -> str:
    """Salah/kosong terbuka satu per satu; yang benar dilipat jadi satu (terbuka bila semuanya benar)."""
    perlu = [item for item in butir if _jenis_hasil(item) != "benar"]
    benar = [item for item in butir if _jenis_hasil(item) == "benar"]
    bagian = ""
    if perlu:
        bagian += (f'<section class="hl-kelompok" aria-labelledby="judul-perlu"><h2 id="judul-perlu">'
                   f'Yang perlu dilihat lagi ({len(perlu)})</h2>{"".join(_soal_lipat(item, bantu_ai, kelas, video) for item in perlu)}</section>')
    if benar:
        terbuka = "" if perlu else " open"
        bagian += (f'<details class="hl-lipat"{terbuka}><summary>Soal yang benar ({len(benar)})</summary>'
                   f'{_daftar_kartu(benar)}</details>')
    return bagian


KALIMAT_FOKUS_HASIL = "Soal yang sudah sering benar akan makin jarang muncul di Latihan Fokus."


def _baris_waktu(detik: int, terbaik: bool) -> str:
    """Baris "Waktu 12 menit"; "· nilai terbaikmu" ditambahkan bila sesi ini nilai terbaik untuk modenya."""
    tambahan = " · nilai terbaikmu" if terbaik else ""
    return f"<p>Waktu {menit_teks(detik)}{tambahan}</p>"


def teks_skor_bobot(hasil: R.HasilRinci) -> str:
    """"Skor OSN 12,75 dari 36,5" untuk sesi berformat skor berbobot; kosong untuk skor biasa (banyak benar)."""
    skor = hasil.skor_bobot
    if skor is None:
        return ""
    return f"{skor.nama} {FB.angka_skor(skor.nilai)} dari {FB.angka_skor(skor.maks)}"


def _baris_skor_bobot(hasil: R.HasilRinci) -> str:
    teks = teks_skor_bobot(hasil)
    return f'<p class="hl-sub hl-skor-bobot">{_e(teks)}</p>' if teks else ""


def halaman_hasil_anak(hasil: R.HasilRinci, banding: str = "", naik: bool = False, terbaik: bool = False,
                       fokus: bool = False, bantu_ai: bool = False, kelas=None,
                       video: Optional[Mapping[str, str]] = None) -> bytes:
    """Hasil setelah sesi selesai: ringkasan, peta nomor, bar topik, soal yang perlu dilihat lagi, lalu yang benar.

    `banding` = kalimat pembanding dengan latihan sebelumnya (kosong bila tidak ada pembanding yang sah).
    `naik` = nilai lebih tinggi dari sesi sebelumnya yang sah (tidak lagi dipakai tampilan sejak maskot hasil diganti bintang;
    parameter dipertahankan untuk pemanggil).
    `terbaik` = sesi ini nilai terbaik sah untuk modenya (hanya menambah "· nilai terbaikmu" di baris Waktu).
    `fokus` = sesi Latihan Fokus: label Fokus, tanpa banding dan nilai terbaik, tombol "Fokus lagi" ke pengantar.
    `bantu_ai` = sakelar `ortu_bantu_ai_aktif` hidup (dibaca pemanggil): soal salah/kosong ber-pembahasan mendapat tombol
    salin pertanyaan untuk AI; `kelas` (1-6 atau None) hanya untuk kalimat jenjang. Tanpa tombol sungguhan, halaman
    byte-identik dengan `bantu_ai=False` (tanpa skrip, tanpa gaya tambahan).
    `video` = peta template_id -> id video YouTube (`lomba_video.peta`, dibaca pemanggil): soal salah/kosong dengan jenis
    ber-video mendapat tombol "Tonton caranya"; skrip dan gaya video ditambahkan hanya bila ada tombol sungguhan.
    """
    habis = hasil.sesi.status == K.WAKTU_HABIS
    judul = (f'<h1 class="hl-habis">{KP.IKON_JAM_KECIL}Waktu habis!</h1>' if habis
             else '<h1 class="judul">Sesi selesai!</h1>')
    kalimat = f'<p class="hl-banding">{_e(banding)}</p>' if banding else ""
    mode = hasil.sesi.mode if hasil.sesi.mode in PK.MODE_SAH else PK.MODE_LATIHAN
    label_ulang = "Simulasi lagi" if mode == PK.MODE_SIMULASI else "Latihan lagi"
    label_mode = PK.LABEL_FOKUS if fokus else PK.LABEL_MODE[mode]
    catatan_fokus = f'<p class="hl-sub">{_e(KALIMAT_FOKUS_HASIL)}</p>' if fokus else ""
    ulang = (f'<a class="tombol tombol-amber" href="{P.ALAMAT_FOKUS}">Fokus lagi</a>' if fokus else
             f'<form method="post" action="{P.ALAMAT_MULAI}"><input type="hidden" name="mode" value="{mode}">'
             f'<button type="submit" class="tombol tombol-amber">{label_ulang}</button></form>')
    bintang = _bintang_aman(hasil.nilai, hasil.jumlah_soal)
    kelompok = _kelompok_soal(hasil.butir, bantu_ai, kelas, video)
    ada_tombol = BA.AWAL_TOMBOL_SOAL in kelompok      # markup tombol sungguhan; teks DB sudah di-escape, tak bisa menirunya
    ada_video = LVP.ada_tombol(kelompok)
    isi = f"""{KP.bilah_beranda()}
<main class="isi hasil-lomba"><section class="hl-kartu hl-ringkas-anak">
<p class="hl-mode">{label_mode}</p>
{judul}
<p class="angka-besar"><span class="sr-saja">Nilai: </span>{int(hasil.nilai)}<small>/{int(hasil.jumlah_soal)}</small></p>
{_baris_skor_bobot(hasil)}{_baris_waktu(hasil.waktu_terpakai_detik, terbaik and not fokus)}
<p class="hl-bintang-besar" role="img" aria-label="{bintang} bintang">{_bintang_tiga(bintang)}</p>{kalimat}{catatan_fokus}
<p class="hl-semangat">{pesan_semangat(hasil.nilai, hasil.jumlah_soal)}</p>
</section>
<section aria-labelledby="judul-peta"><h2 id="judul-peta" class="sr-saja">Peta soal</h2>{_peta_nomor(hasil.butir)}{_catatan_peta(hasil.butir)}</section>
<section aria-labelledby="judul-topik"><h2 id="judul-topik" class="sr-saja">Nilai tiap topik</h2>{_ubin_topik(hasil.per_topik)}</section>
{kelompok}
<div class="aksi aksi-hasil"><a class="tombol sekunder" href="{KP.ALAMAT_BERANDA}">Kembali</a>
{ulang}</div></main>"""
    gaya = GAYA_HASIL + GAYA_HASIL_ANAK + (GAYA_BANTU_AI_ANAK if ada_tombol else "") + (LVP.GAYA_VIDEO if ada_video else "")
    gaya += lomba_gelap.GAYA_HASIL_GELAP
    skrip = (BA.SKRIP_BANTU_AI if ada_tombol else "") + (LVP.SKRIP_VIDEO if ada_video else "")
    return P.dokumen("Hasil latihan", isi, skrip=skrip, gaya_tambahan=gaya)
