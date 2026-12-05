"""Bagian bawah Laporan Perkembangan mengikuti mockup Ruang Kerja (4 Des 2026): aspek berpikir dan perilaku belajar
(kunci `lengkap`, sakelar `laporan_lengkap_aktif`), kartu guru + kehadiran, urutan belajar berikutnya, dan penutup.

Semua kalimat memakai templat tetap yang dipilih dari data (tanpa AI); bila data tidak mendukung kalimat mockup, dipakai
kalimat netral. Grafik SVG server-side tanpa JS dan tanpa atribut gaya. Tanpa kunci, jawaban, malrule, atau kode diagnosis.
Baris "Memakai papan coret" dari mockup sengaja tidak ada: papan coret hanya kanvas lokal tanpa rekaman (plan 19 Nov 2026).
"""
from __future__ import annotations

import html
from typing import List, Optional, Sequence

import brand
import design_tokens as T
import lencana_les
from peta_jenis_kesalahan import AMBANG_CEPAT_DETIK

TINGKAT_KET = {1: "Fakta dan istilah", 2: "Arti konsep", 3: "Memakai cara hitung", 4: "Soal cerita"}
STATUS_MULAI = "Mulai bisa"
STATUS_NAIK = "Naik"
STATUS_TETAP = "Tetap"
STATUS_TURUN = "Turun"
# Bar aspek hijau bila minimal 60% soal tingkat itu benar di cek ulang (mockup: 3/5 hijau, 2/5 amber).
PERSEN_HIJAU_ASPEK = 60
MAKS_TITIK_HADIR = 24
LEBAR_JALUR_ASPEK = 120  # satuan viewBox; kolom aspek sempit (setengah kartu)
# Deskripsi langkah per (kelas cek ulang, materi), diturunkan dari templat `cek_materi.BLUEPRINT` kelas itu supaya orang
# tua tidak membaca keterampilan yang tidak dicek. Kelas tanpa blueprint 20 soal / tidak dikenal = tanpa deskripsi.
_DESKRIPSI_5_6 = {
    "Bilangan dasar": "Nilai tempat bilangan besar, pembulatan, dan soal cerita dua langkah.",
    "Pecahan": "Pecahan, desimal, dan persen, lalu soal cerita.",
    "Pengukuran": "Mengubah satuan sebelum menghitung.",
    "Data & diagram": "Membaca diagram batang dan garis, lalu rata-rata.",
}
DESKRIPSI_MATERI = {
    1: {"Bilangan dasar": "Membilang benda, nilai tempat, dan membandingkan bilangan.",
        "Penjumlahan & pengurangan": "Menjumlah dan mengurang sampai 20, lalu soal cerita.",
        "Pengukuran": "Membandingkan panjang dan berat, lalu urutan waktu.",
        "Data & diagram": "Membaca diagram gambar dan turus.",
        "Geometri": "Mengenali bentuk, posisi, dan pola bangun."},
    2: {"Bilangan dasar": "Nilai tempat dan menjumlah sampai 100.",
        "Pecahan": "Mengenal setengah dan bagian yang sama besar.",
        "Pengukuran": "Membaca jam dan mengukur dengan satuan baku.",
        "Data & diagram": "Membaca turus dan diagram gambar.",
        "Geometri": "Mengenali bangun, posisi, dan pola."},
    3: {"Bilangan dasar": "Perkalian, pembagian, dan soal cerita dua langkah.",
        "Pecahan": "Membaca dan membandingkan pecahan, lalu soal cerita.",
        "Pengukuran": "Mengubah satuan sebelum menghitung.",
        "Data & diagram": "Membaca tabel turus dan selisih data.",
        "Geometri": "Keliling dan luas bangun datar."},
    4: {"Bilangan dasar": "Perkalian, pembagian, dan soal cerita dua langkah.",
        "Pecahan": "Menyamakan penyebut, lalu soal cerita pecahan.",
        "Pengukuran": "Mengubah satuan sebelum menghitung.",
        "Data & diagram": "Membaca tabel turus, lalu rata-rata.",
        "Geometri": "Sudut segitiga, lalu keliling dan luas."},
    5: {**_DESKRIPSI_5_6, "Geometri": "Sudut, lalu luas bangun gabungan dan arsiran."},
    6: {**_DESKRIPSI_5_6, "Geometri": "Sudut, lingkaran, dan luas arsiran."},
}
SAPAAN_GURU = ("kak", "bu", "pak", "ibu", "bapak", "mas", "mbak", "miss", "ms", "mr", "mrs")
COPY_URUT_SUB = "Disusun ulang dari hasil cek ulang."
COPY_SELESAI = "Selesai di paket ini."
COPY_SEMUA_KUAT = "Semua materi cek sudah dikuasai. Guru akan memilih materi lanjutan."
COPY_TAGLINE = "makin jago karena tahu caranya"
COPY_TIM = "Tim Jagomat"
COPY_PENUTUP_NETRAL = ("Terima kasih sudah menemani belajar. Perubahan kecil yang konsisten lebih berarti daripada satu "
                       "angka: pakai laporan ini untuk memilih langkah berikutnya.")


def _e(nilai) -> str:
    return html.escape(str(nilai))


def gabung(butir: Sequence[str]) -> str:
    """["A", "B", "C"] -> "A, B dan C" (sudah di-escape)."""
    aman = [_e(b) for b in butir]
    return aman[0] if len(aman) == 1 else ", ".join(aman[:-1]) + " dan " + aman[-1]


def jalur(awal: int, akhir: int, total: int, hijau: Optional[bool] = None, lebar: int = 300) -> str:
    """Jalur geser awal -> akhir (SVG hiasan, angka ada di teks): titik awal berongga, titik akhir berwarna, sekat per soal.

    Warna hijau bila `hijau` benar; bawaan = akhir sudah penuh (dikuasai), selain itu amber. `lebar` lebih kecil untuk
    kolom sempit supaya tinggi jalur tetap terbaca."""
    total = max(1, int(total))

    def _x(n: int) -> float:
        return 10 + lebar * max(0, min(total, int(n))) / total
    kuasai = (int(akhir) >= total) if hijau is None else bool(hijau)
    kiri, kanan = sorted((_x(awal), _x(akhir)))
    bar = (f'<rect class="{"lp-jalur-bar-kuasai" if kuasai else "lp-jalur-bar-perlu"}" x="{kiri:.1f}" y="7" '
           f'width="{kanan - kiri:.1f}" height="8" rx="4"/>' if kanan > kiri else "")
    sekat = "".join(f'<line class="lp-jalur-sekat" x1="{_x(i):.1f}" y1="7" x2="{_x(i):.1f}" y2="15"/>'
                    for i in range(1, total))
    return (f'<svg class="lp-jalur" viewBox="0 0 {lebar + 20} 22" aria-hidden="true" focusable="false">'
            f'<rect class="lp-jalur-alas" x="10" y="7" width="{lebar}" height="8" rx="4"/>{sekat}' + bar
            + f'<ellipse class="lp-jalur-awal" cx="{_x(awal):.1f}" cy="11" rx="7" ry="7"/>'
            f'<ellipse class="{"lp-jalur-akhir-kuasai" if kuasai else "lp-jalur-akhir-perlu"}" cx="{_x(akhir):.1f}" '
            'cy="11" rx="7" ry="7"/></svg>')


def baris_db(nama: str, kecil: str, awal: int, akhir: int, total: int, status: str, kelas_status: str,
             hijau: Optional[bool] = None, lebar: int = 300) -> str:
    """Satu baris "nama | jalur | awal -> akhir | status" (dipakai per materi dan aspek berpikir)."""
    sub = f'<small>{_e(kecil)}</small>' if kecil else ""
    return (f'<li><span class="lp-nm"><b>{_e(nama)}</b>{sub}</span>{jalur(awal, akhir, total, hijau, lebar)}'
            f'<span class="lp-angka"><span class="lp-dari">{int(awal)}</span> → {int(akhir)}</span>'
            f'<span class="lp-status {kelas_status}">{_e(status)}</span></li>')


# --- Aspek berpikir ---------------------------------------------------------------------------------------------


def _status_aspek(awal: int, akhir: int) -> tuple:
    if akhir > awal:
        return (STATUS_MULAI, "lp-s-perlu") if awal == 0 else (STATUS_NAIK, "lp-s-kuasai")
    return (STATUS_TETAP, "") if akhir == awal else (STATUS_TURUN, "lp-s-turun")


def _sub_aspek(pasangan: List[tuple]) -> str:
    from peta_aspek import NAMA_TINGKAT
    total = {int(b["total"]) for _, b in pasangan}
    awal = (f"Soal benar dari {total.pop()} soal per tingkat." if len(total) == 1
            else "Soal benar per tingkat, cek pertama → cek ulang.")
    naik = [(int(b["benar"]) - int(a["benar"]), a["tingkat"]) for a, b in pasangan]
    terbesar = max((d for d, _ in naik), default=0)
    if terbesar <= 0:
        return awal
    nama = [NAMA_TINGKAT.get(t, str(t)).lower() for d, t in sorted(naik, key=lambda x: x[1]) if d == terbesar]
    return f"{awal} Kenaikan terbesar ada di {gabung(nama)}."


def aspek(pasang_aspek) -> str:
    """Aspek berpikir: baris dumbbell per tingkat (Menalar di atas), status, kalimat kenaikan terbesar; tabel sr-only."""
    if not pasang_aspek:
        return ""
    from peta_aspek import NAMA_TINGKAT
    awal, akhir = pasang_aspek
    pasangan = [(a, b) for a, b in zip(awal, akhir) if a["total"] or b["total"]]
    if not pasangan:
        return ""
    baris, tabel = [], []
    for a, b in sorted(pasangan, key=lambda x: -int(x[0]["tingkat"])):
        nama = NAMA_TINGKAT.get(a["tingkat"], a["tingkat"])
        total = max(int(a["total"]), int(b["total"]), 1)
        status, kelas = _status_aspek(int(a["benar"]), int(b["benar"]))
        hijau = int(b["benar"]) * 100 >= PERSEN_HIJAU_ASPEK * total
        baris.append(baris_db(str(nama), TINGKAT_KET.get(a["tingkat"], ""), a["benar"], b["benar"], total, status,
                              kelas, hijau, LEBAR_JALUR_ASPEK))
        tabel.append(f'<tr><td>{_e(nama)}</td><td>{a["benar"]}/{a["total"]}</td><td>{b["benar"]}/{b["total"]}</td></tr>')
    sr = ('<table class="lp-tabel lp-sr-only"><thead><tr><th>Aspek</th><th>Cek pertama</th><th>Cek ulang</th></tr>'
          f'</thead><tbody>{"".join(tabel)}</tbody></table>')
    return (f'<section class="lp-blok lp-aspek" aria-labelledby="lp-h-aspek"><h3 id="lp-h-aspek">Aspek berpikir</h3>'
            f'<p class="lp-sub">{_sub_aspek(pasangan)}</p>'
            f'<ul class="lp-materi lp-aspek-daftar" aria-hidden="true">{"".join(baris)}</ul>{sr}</section>')


# --- Perilaku belajar -------------------------------------------------------------------------------------------


def _menit(detik) -> Optional[int]:
    try:
        nilai = int(detik)
    except (TypeError, ValueError):
        return None
    return None if nilai < 0 else (nilai + 30) // 60  # dibulatkan ke menit terdekat (30 detik ke atas)


def _ket_tebak(awal: int, akhir: int) -> str:
    if akhir == 0:
        return "Tidak ada lagi soal yang dijawab asal." if awal > 0 else "Tidak ada soal yang dijawab asal."
    if akhir < awal:
        return "Lebih sedikit soal yang dijawab asal."
    return "Masih ada soal yang dijawab cepat tanpa menghitung."


def _ket_lewat(awal: int, akhir: int) -> str:
    if akhir == 0:
        return "Semua soal dicoba."
    return "Lebih sedikit soal yang dilewati." if akhir < awal else "Masih ada soal yang dilewati."


def _ket_periksa(awal: dict, akhir: dict) -> str:
    from peta_v3_perilaku import _kalimat_periksa
    if int(akhir.get("ganti") or 0) > int(awal.get("ganti") or 0):
        return "Mulai mengecek sebelum menyimpan jawaban."
    return _kalimat_periksa(int(akhir.get("ganti") or 0), int(akhir.get("maks_ganti") or 0))


def _ket_waktu(m_awal: Optional[int], m_akhir: Optional[int], tebak_turun: bool) -> str:
    if m_awal is None or m_akhir is None:
        return "Waktu cek tidak tercatat lengkap."
    if m_akhir > m_awal:
        return ("Sedikit lebih lama, dengan lebih sedikit jawaban asal." if tebak_turun
                else "Lebih lama dari cek pertama.")
    return "Lebih cepat dari cek pertama." if m_akhir < m_awal else "Sama dengan cek pertama."


def _ubin(label: str, awal, akhir: str, ket: str) -> str:
    return (f'<li><span class="lp-ubin-lbl">{_e(label)}</span><span class="lp-ubah"><s>{_e(awal)}</s> → '
            f'<em>{_e(akhir)}</em></span><p>{_e(ket)}</p></li>')


def perilaku(pasang_perilaku) -> str:
    """Empat ubin: menebak (di bawah ambang detik), soal dilewati, memeriksa ulang, total waktu."""
    if not pasang_perilaku:
        return ""
    awal, akhir = pasang_perilaku
    tebak_a, tebak_b = int(awal.get("cepat") or 0), int(akhir.get("cepat") or 0)
    lewat_a, lewat_b = int(awal.get("dilewati") or 0), int(akhir.get("dilewati") or 0)
    ganti_a, ganti_b = int(awal.get("ganti") or 0), int(akhir.get("ganti") or 0)
    m_a, m_b = _menit(awal.get("durasi_detik")), _menit(akhir.get("durasi_detik"))
    ubin = (_ubin(f"Menebak (di bawah {AMBANG_CEPAT_DETIK} detik)", tebak_a, f"{tebak_b} soal", _ket_tebak(tebak_a, tebak_b))
            + _ubin("Soal dilewati", lewat_a, f"{lewat_b} soal", _ket_lewat(lewat_a, lewat_b))
            + _ubin("Memeriksa ulang jawaban", ganti_a, f"{ganti_b} kali", _ket_periksa(awal, akhir))
            + _ubin("Total waktu", "-" if m_a is None else m_a, "-" if m_b is None else f"{m_b} menit",
                    _ket_waktu(m_a, m_b, tebak_b < tebak_a)))
    jumlah = akhir.get("jumlah")
    sub = (f"Dari rekaman {int(jumlah)} soal di cek pertama dan cek ulang." if jumlah
           else "Dari rekaman soal di cek pertama dan cek ulang.")
    return (f'<section class="lp-blok lp-perilaku" aria-labelledby="lp-h-perilaku"><h3 id="lp-h-perilaku">Perilaku belajar'
            f'</h3><p class="lp-sub">{_e(sub)}</p><ul class="lp-ubin">{ubin}</ul></section>')


# --- Kartu guru dan urutan ---------------------------------------------------------------------------------------


def inisial(nama: str) -> str:
    """Huruf pertama nama guru tanpa sapaan ("Kak Mutia" -> "M"); kosong -> "G"."""
    kata = [k for k in str(nama or "").split() if k.strip(".").lower() not in SAPAAN_GURU] or str(nama or "").split()
    return (kata[0][:1] if kata else "G").upper()


def _titik_hadir(hadir: int, jumlah: int) -> str:
    jumlah = max(0, min(MAKS_TITIK_HADIR, int(jumlah)))
    hadir = max(0, min(jumlah, int(hadir)))
    titik = '<span class="lp-h-ya"></span>' * hadir + "<span></span>" * (jumlah - hadir)
    return f'<div class="lp-hadir" aria-hidden="true">{titik}</div>' if jumlah else ""


def _meta_paket(paket: dict) -> str:
    bagian = []
    if paket.get("tugas"):
        bagian.append(f'Tugas dikirim {int(paket["tugas_terkirim"])} dari {int(paket["tugas"])}')
    bagian.append(f'{int(paket.get("bintang") or 0)} bintang')
    lencana = [lencana_les.nama(k) for k in paket.get("lencana") or [] if k in lencana_les.NAMA]
    if lencana:
        bagian.append("Lencana " + ", ".join(lencana))
    return " · ".join(bagian)


def kartu_guru(paket: dict, guru: Optional[str], nama_anak: str, catatan: Optional[dict],
               topik_tampil: bool) -> str:
    """Kartu "Catatan <guru>": identitas guru, kehadiran (titik), ringkasan tugas/bintang, catatan akhir paket."""
    jumlah, hadir = int(paket["jumlah"]), int(paket["hadir"])
    if catatan:
        judul = f"Catatan {guru}" if guru else "Catatan guru"
    else:
        judul = "Selama paket"
    ident = ""
    if guru:
        ident = (f'<div class="lp-guru-id"><span class="lp-avatar" aria-hidden="true">{_e(inisial(guru))}</span>'
                 f'<span><b>{_e(guru)}</b><small>Guru les {_e(nama_anak)} · paket {jumlah} sesi</small></span></div>')
    topik = ""
    if topik_tampil and paket.get("topik"):
        topik = f'<p class="lp-sub">Materi yang dilatih di les: {_e(", ".join(paket["topik"]))}.</p>'
    kutip = f'<blockquote class="lp-catatan">{_e(catatan["teks"])}</blockquote>' if catatan else ""
    return (f'<section class="lp-blok lp-guru" aria-labelledby="lp-h-guru"><h3 id="lp-h-guru">{_e(judul)}</h3>{ident}'
            f'<p class="lp-sub">Kehadiran {hadir} dari {jumlah} sesi</p>{_titik_hadir(hadir, jumlah)}'
            f'<p class="lp-sub">{_e(_meta_paket(paket))}</p>{topik}{kutip}</section>')


def urutan(selesai: List[str], masih: List[str], berikutnya: Optional[str], kelas: Optional[int] = None) -> str:
    """Urutan belajar berikutnya: materi yang tuntas paket ini bertanda ✓, lalu materi yang masih perlu bernomor."""
    butir = "".join(f'<li class="lp-selesai"><span class="lp-no" aria-hidden="true">✓</span><span><b>{_e(m)}</b>'
                    f'<small>{_e(COPY_SELESAI)}</small></span></li>' for m in selesai)
    for i, m in enumerate(masih, start=1):
        ket = DESKRIPSI_MATERI.get(kelas, {}).get(m)
        kecil = f"<small>{_e(ket)}</small>" if ket else ""
        butir += f'<li><span class="lp-no">{i}</span><span><b>{_e(m)}</b>{kecil}</span></li>'
    kosong = "" if masih else f'<p class="lp-sub">{_e(COPY_SEMUA_KUAT)}</p>'
    akhir = (f'<p class="lp-berikut"><strong>Cek ulang berikutnya:</strong> {_e(berikutnya)}</p>' if berikutnya else "")
    daftar = f'<ol class="lp-urutan">{butir}</ol>' if butir else ""
    return (f'<section class="lp-blok lp-urut" aria-labelledby="lp-h-urut"><h3 id="lp-h-urut">Urutan belajar berikutnya'
            f'</h3><p class="lp-sub">{_e(COPY_URUT_SUB)}</p>{daftar}{kosong}{akhir}</section>')


# --- Penutup -----------------------------------------------------------------------------------------------------


def tebak_hilang(pasang_perilaku) -> bool:
    """Cek pertama ada jawaban asal (di bawah ambang detik), cek ulang tidak ada sama sekali."""
    if not pasang_perilaku:
        return False
    awal, akhir = pasang_perilaku
    return int(awal.get("cepat") or 0) > 0 and int(akhir.get("cepat") or 0) == 0


def penutup(nama_anak: str, dikuasai_baru: List[str], beda_skor: int, pasang_perilaku) -> str:
    """Pesan penutup + maskot. Pembuka dipilih dari data; tanpa kemajuan = kalimat netral (tanpa "langkah besar")."""
    if tebak_hilang(pasang_perilaku):
        buka = _e("Dari menebak menjadi menghitung dulu.")
    elif dikuasai_baru:
        buka = f"{gabung(dikuasai_baru)} sekarang dikuasai."  # gabung sudah meng-escape
    elif beda_skor > 0:
        buka = _e(f"Naik {int(beda_skor)} poin sejak cek pertama.")
    else:
        buka = ""
    if buka:
        teks = f'{buka} Itu langkah besar, {_e(nama_anak)} <span>{_e(COPY_TAGLINE)}</span>.'
    else:
        teks = _e(COPY_PENUTUP_NETRAL)
    maskot = brand.maskot("menyapa", 96, kelas="lp-maskot-penutup")
    return (f'<section class="lp-penutup" aria-label="Pesan penutup"><div><p>{teks}</p><small>{_e(COPY_TIM)}</small>'
            f'</div>{maskot}</section>')


GAYA_BAWAH = f"""
.lp-jalur-sekat {{ stroke: {T.LATAR_KARTU}; stroke-width: 2; }}
.lp-dua {{ display: grid; gap: {T.SP_3}; align-items: start; }}
.lp-sub {{ margin: 0; font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.45; color: {T.TEKS_VARIAN}; }}
.lp-dari {{ color: {T.TEKS_VARIAN}; font-weight: 700; }}
.lp-ubin {{ list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: 1fr 1fr; gap: {T.SP_2}; }}
.lp-ubin li {{ display: grid; gap: 2px; align-content: start; padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_KARTU};
  background: {T.ANAK_LATAR_KARTU_HALUS}; border: 1px solid {T.ANAK_BORDER}; }}
.lp-ubin p {{ margin: 0; font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.4; color: {T.TEKS_VARIAN}; }}
.lp-ubin-lbl {{ font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_VARIAN}; }}
.lp-ubah {{ font: 800 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-variant-numeric: tabular-nums; }}
.lp-ubah s {{ color: {T.TEKS_VARIAN}; font-weight: 700; }}
.lp-ubah em {{ font-style: normal; color: {T.ANAK_BAIK_TEKS}; }}
.lp-guru-id {{ display: flex; align-items: center; gap: {T.SP_3}; }}
.lp-guru-id > span:last-child {{ display: grid; gap: 1px; }}
.lp-guru-id b {{ font: 800 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lp-guru-id small {{ font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.lp-avatar {{ display: grid; place-items: center; width: 2.5rem; height: 2.5rem; flex: none; border-radius: {T.RADIUS_BULAT};
  background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; font: 800 {T.UKURAN_BADAN_LAYAR}/1 {T.FONT_HEADLINE}; }}
.lp-hadir {{ display: flex; gap: 4px; }}
.lp-hadir span {{ flex: 1; height: 8px; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_NETRAL_LATAR}; }}
.lp-hadir .lp-h-ya {{ background: {T.AKSEN_MURID_UTAMA}; }}
.lp-catatan {{ white-space: pre-line; margin: 0; padding: {T.SP_2} {T.SP_3}; border-left: 3px solid {T.AKSEN_MURID_UTAMA};
  border-radius: 0 {T.RADIUS_KARTU} {T.RADIUS_KARTU} 0; background: {T.ANAK_LATAR_KARTU_HALUS}; color: {T.TEKS_JUDUL};
  font-size: {T.UKURAN_TEKS_LABEL}; line-height: 1.55; }}
.lp-urutan {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_2}; }}
.lp-urutan li {{ display: grid; grid-template-columns: 1.75rem 1fr; gap: {T.SP_3}; align-items: center;
  padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_PERHATIAN_LATAR}; }}
.lp-urutan li.lp-selesai {{ background: {T.ANAK_BAIK_LATAR}; }}
.lp-urutan li > span:last-child {{ display: grid; gap: 1px; }}
.lp-urutan b {{ font: 800 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lp-urutan small {{ font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.lp-no {{ display: grid; place-items: center; width: 1.75rem; height: 1.75rem; border-radius: {T.RADIUS_BULAT};
  background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; font: 800 {T.UKURAN_TEKS_CATATAN}/1 {T.FONT_HEADLINE}; }}
.lp-selesai .lp-no {{ background: {T.LAPORAN_V3_HIJAU}; color: {T.TEKS_PUTIH}; }}
.lp-berikut {{ margin: 0; padding-top: {T.SP_2}; border-top: 1px dashed {T.ANAK_BORDER}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.lp-penutup {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_3}; padding: {T.SP_3} {T.SP_4};
  border-radius: {T.RADIUS_KARTU_BESAR}; background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.lp-penutup > div {{ display: grid; gap: {T.SP_1}; }}
.lp-penutup p {{ margin: 0; font: 800 {T.UKURAN_BAGIAN_DEWASA}/1.35 {T.FONT_HEADLINE}; color: {T.TEKS_PUTIH}; }}
.lp-penutup p span {{ color: {T.LAPORAN_V3_AMBER_DI_TEAL}; }}
.lp-penutup small {{ font: 700 {T.UKURAN_TEKS_CATATAN}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_PUTIH}; }}
.lp-maskot-penutup {{ width: 64px; height: auto; flex: none; }}
@container (min-width: 20rem) {{
  .lp-aspek-daftar li {{ grid-template-columns: 6rem minmax(3rem, 1fr) 2.75rem 5.25rem;
    grid-template-areas: "nm jalur angka status"; }}
}}
"""
