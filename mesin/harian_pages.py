"""Halaman HTML Latihan Harian untuk anak, kartu beranda murid, dan blok ringkasan halaman orang tua (murni render).

Menerima data AMAN dari `harian_latihan_store`. `SoalAnak` tidak memuat kunci atau pembahasan; `UmpanBalik` (kunci,
pembahasan, benar/salah) hanya diberikan setelah soal itu terjawab, jadi halaman soal yang belum dijawab TIDAK PERNAH
berisi kunci atau pembahasan. Semua teks dari DB di-escape (`pecahan.render` meng-escape sendiri); hanya markup visual
dari `visual_renderer` yang disisipkan apa adanya. Tanpa JS: pilihan = radio native, kirim = tombol form.
Tanpa peringkat atau perbandingan antar anak.
"""
from __future__ import annotations

import datetime
import html
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

import brand
import child_beranda_ikon as ikon_beranda
import harian_gelap
import harian_latihan_store as hs
import harian_langganan_dasar as paket_dasar
import harian_ortu_visual as V
import harian_style
import harian_tingkat as ht
import murid_shell as MS
import pecahan
import playful_components as C
import visual_renderer
from pesanan_transfer_pages import rupiah
from playful_style import GAYA_CERIA
from style_stitch import gaya_stitch

DASAR = "/murid/latihan-harian"
ALAMAT_AWAL = DASAR
ALAMAT_MULAI = DASAR + "/mulai"
ALAMAT_GANTI = DASAR + "/ganti"
AKSI_GANTI = "harian_ganti"  # token form "Ganti latihan" (terikat akun+sesi+aksi)
ALAMAT_ORANG_TUA = "/murid/orang-tua"  # halaman orang tua (di balik PIN tirai) memuat kartu langganan F5
COPY_JUDUL = "Latihan Harian"
COPY_GANTI = "Ganti latihan"
COPY_GANTI_TAUTAN = "Salah pilih kelas? Ganti latihan."
COPY_HABIS = "Jatah latihan gratis hari ini sudah dipakai"
COPY_HABIS_JUDUL = "Hebat, latihan hari ini selesai!"
COPY_HABIS_BESOK = "Besok kamu bisa latihan lagi."
COPY_TOMBOL_ORTU = "Untuk Ayah/Bunda · lihat paket"
COPY_POIN_ORTU = ("Sesi sebanyak yang anak mau", "1 sesi gratis tetap ada tiap hari")
COPY_PILIH_NETRAL = "Pilih kelasmu ya."
COPY_CATATAN_KELAS = "Boleh pilih kelas lain untuk mengulang atau menantang diri."
COPY_PENGAYAAN = "Pengayaan"
COPY_TIDAK_BISA_SIAP = "Soal belum bisa disiapkan"


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def alamat_sesi(sesi_id: int, nomor: Optional[int] = None) -> str:
    dasar = "%s/sesi/%d" % (DASAR, int(sesi_id))
    return dasar if nomor is None else "%s?no=%d" % (dasar, int(nomor))


def alamat_jawab(sesi_id: int) -> str:
    return "%s/sesi/%d/jawab" % (DASAR, int(sesi_id))


def alamat_ringkasan(sesi_id: int) -> str:
    return "%s/sesi/%d/ringkasan" % (DASAR, int(sesi_id))


@dataclass(frozen=True)
class Rute:
    """Alamat satu jenis sesi untuk layar soal/ringkasan yang sama (Latihan Harian atau Ulangi soal salah, P5 5b)."""

    sesi: Callable = alamat_sesi
    jawab: Callable = alamat_jawab
    ringkasan: Callable = alamat_ringkasan
    tutup: str = ALAMAT_AWAL
    judul: str = ""  # "" = judul tingkat sesi


RUTE_HARIAN = Rute()


def dokumen(judul: str, isi: str, kanan: str = "") -> bytes:
    """Dokumen lengkap bergaya murid; slot kanan topbar = tautan kembali. Gaya gelap (`harian_gelap`) dimuat paling
    akhir dan hanya aktif saat perangkat memilih gelap."""
    topbar = MS.topbar_murid(kanan or MS.aksi_topbar("/murid", "Beranda", MS.PANAH_KEMBALI))
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{_e(brand.judul(judul))}</title>{brand.tag_kepala()}
{MS.kepala_murid(gaya_stitch() + harian_style.GAYA_HARIAN + GAYA_CERIA + harian_gelap.GAYA_HARIAN_GELAP, cetak=False)}</head>
<body class="st"><div class="murid-wadah-st">{topbar}
<main id="utama" class="murid-kanvas-st hr-isi">{isi}</main></div></body></html>""".encode("utf-8")


def _judul_tingkat(kode: str) -> str:
    try:
        return ht.ambil_tingkat(kode).judul
    except KeyError:
        return ""


# --- beranda tingkat ---------------------------------------------------------------------------

COPY_JUDUL_BERANDA = "Mau latihan apa hari ini?"
COPY_SUB_BERANDA = "10 soal sekali latihan. Bisa ganti kapan saja."
COPY_BAGIAN_BARU = "Latihan baru"
COPY_MULAI_SOAL = "Mulai 10 soal"


COPY_JAGOAN_PLUS = "Jagoan Plus"
# Arti chip Jagoan Plus untuk anak gratis (masukan uji 17 Des 2026); senada dengan `ulangi_pages.COPY_PLUS_ISI`.
COPY_PLUS_KELAS = "Kelas berlabel Jagoan Plus terbuka setelah Ayah/Bunda berlangganan Latihan Harian."
COPY_PLUS_TAUTAN = "Lihat paket"
COPY_BAGIAN_TANTANGAN = "Tantangan"  # judul bagian di layar pilih kelas (mockup Ruang Anak layar 2); nama tingkat tetap "Tantangan OSN ..."
ID_FORM_PILIH = "form-pilih-kelas"  # id form pilih kelas; elemen di luar elemen form menunjuknya lewat atribut form=
# Jujur ke anak: tidak ada rotasi mingguan; satu latihan = 10 soal (sama dengan COPY_MULAI_SOAL).
COPY_TANTANGAN_OSN = "Tantangan OSN · soal tipe olimpiade, 10 soal per latihan"


def _baris_tingkat(tingkat: ht.Tingkat, saran: Optional[str], terakhir: Optional[str],
                   batasi: bool = False, skor_cek: Optional[int] = None, awal: Optional[str] = None,
                   form_id: str = "") -> str:
    """Satu baris pilihan kelas (mockup 2 Des, layar 2): nomor, judul + keterangan, dan chip Saran/Terakhir/Jagoan Plus.

    Baris aktif = radio `tingkat` di dalam SATU form dengan satu tombol "Mulai 10 soal" (`awal` = kode yang terpilih dari
    awal). `batasi` (anak gratis dengan saran dikenal, P5 5c): baris selain saran hanya keterangan Jagoan Plus tanpa input;
    ini cuma tampilan, penegakan ada di POST (`harian_http._post_mulai`). `skor_cek` tampil di baris saran sebagai
    "N% dikuasai". Pada `batasi`, baris saran tampil tersorot tanpa radio; kodenya dikirim lewat input
    tersembunyi (D3). `form_id` (bila diisi) mengikat radio ke form pilih kelas lewat atribut `form=`, untuk baris yang
    letaknya di luar elemen form (bagian Tantangan, sesudah kartu Ulangi).
    """
    osn = tingkat.kelas is None
    nomor = "★" if osn else str(tingkat.kelas)
    ket = _e(tingkat.ringkas)
    if skor_cek is not None and tingkat.kode == saran:
        ket = (f'<span class="hr-bar" aria-hidden="true"><i style="width:{max(0, min(100, int(skor_cek)))}%"></i></span>'
               f'<span class="hr-persen">{int(skor_cek)}% dikuasai</span>')
    isi = (f'<span class="hr-no" aria-hidden="true">{nomor}</span>'
           f'<span class="hr-baris-isi"><b>{_e(tingkat.judul)}</b><span class="hr-ket">{ket}</span></span>')
    if batasi and tingkat.kode != saran:
        label = f'<span class="hr-chip plus">{_e(COPY_JAGOAN_PLUS)}</span>'
        return f'<li><div class="hr-baris hr-plus" aria-disabled="true">{isi}{label}</div></li>'
    if osn:
        tanda = C.stiker(COPY_PENGAYAAN, "kanan")
    elif tingkat.kode == saran:
        tanda = '<span class="hr-chip saran">Saran</span>'
    elif tingkat.kode == terakhir:
        tanda = '<span class="hr-chip">Terakhir</span>'
    else:
        tanda = ""
    if batasi:  # baris saran anak gratis: tersorot tanpa radio, kode lewat input tersembunyi (D3)
        return (f'<li><div class="hr-baris saran">{isi}{tanda}</div>'
                f'<input type="hidden" name="tingkat" value="{_e(tingkat.kode)}"></li>')
    kelas = "hr-baris" + (" osn" if osn else "") + (" saran" if tingkat.kode == saran else "")
    terpilih = " checked" if tingkat.kode == awal else ""
    ikat = f' form="{_e(form_id)}"' if form_id else ""
    return (f'<li><label class="{kelas}"><input{ikat} type="radio" name="tingkat" value="{_e(tingkat.kode)}" required{terpilih}>'
            f'{isi}{tanda}</label></li>')


def _info_plus(ada_ortu: bool) -> str:
    """Satu kalimat arti chip Jagoan Plus; tautan ke halaman orang tua hanya bila halaman itu ada (K3: tanpa nominal)."""
    tautan = f' <a href="{ALAMAT_ORANG_TUA}">{_e(COPY_PLUS_TAUTAN)}</a>' if ada_ortu else ""
    return f'<p class="hr-plus-info">{_e(COPY_PLUS_KELAS)}{tautan}</p>'


def _kelas_ditampilkan(kelas: Sequence[ht.Tingkat], saran: Optional[str], batasi: bool) -> list:
    """Kelas di bagian "Latihan baru". Semua kelas berurutan; pada `batasi` (anak gratis) kelas saran paling atas lalu
    hanya tetangganya (saran-1 dan saran+1 yang ada, di ujung cukup satu). Hanya tampilan; penegakan ada di POST."""
    if not batasi:
        return list(kelas)
    urutan = [t.kode for t in kelas]
    i = urutan.index(saran)
    return [kelas[i]] + [kelas[j] for j in (i - 1, i + 1) if 0 <= j < len(kelas)]


def _daftar_tingkat(saran: Optional[str], terakhir: Optional[str], batasi: bool = False,
                    skor_cek: Optional[int] = None, ada_ortu: bool = True, kartu_ulangi: str = "") -> str:
    """Layar pilih kelas (mockup Ruang Anak layar 2): Latihan baru, kartu Ulangi, Tantangan, lalu SATU tombol besar.

    Satu form pilih kelas (POST `tingkat`, id `ID_FORM_PILIH`) membungkus bagian Latihan baru; radio Tantangan dan tombol
    "Mulai 10 soal" berada di luar elemen form dan terikat lewat atribut `form=`. Dengan begitu `kartu_ulangi` (versi
    pelanggan berupa <form> sendiri) bisa diselipkan di antaranya tanpa form bersarang; pembungkus luar tetap berkelas
    `hr-form-kelas` agar gaya tidak berubah.

    Pilihan awal = kelas saran (bila dikenal), kalau tidak kelas terakhir; tanpa keduanya anak harus memilih dulu.
    `batasi` (anak gratis): Latihan baru hanya kelas saran dan tetangganya (tetangga dan Tantangan terkunci Jagoan Plus),
    catatan "boleh pilih kelas lain" diganti penjelasan Jagoan Plus di atas tombol. `batasi` tanpa saran berupa kelas
    (mis. Tantangan OSN) tidak berlaku: semua kelas tampil seperti anak berlangganan.
    """
    kelas = [t for t in ht.DAFTAR_TINGKAT if t.kelas is not None]
    osn = [t for t in ht.DAFTAR_TINGKAT if t.kelas is None]
    batasi = batasi and saran in {t.kode for t in kelas}
    kode_ada = {t.kode for t in ht.DAFTAR_TINGKAT}
    awal = next((k for k in (saran, terakhir) if k in kode_ada), None)

    def blok(judul, daftar, tambahan="", form_id=""):
        isi = "".join(_baris_tingkat(t, saran, terakhir, batasi, skor_cek, awal, form_id) for t in daftar)
        return (f'<section aria-label="{_e(judul)}"><h2>{_e(judul)}</h2>'
                f'<ul class="hr-daftar{tambahan}">{isi}</ul></section>')

    catatan = "" if batasi else f'<p class="hr-catatan-kelas">{_e(COPY_CATATAN_KELAS)}</p>'  # anak gratis tidak bebas memilih kelas lain
    form = (f'<form method="post" action="{ALAMAT_MULAI}" id="{ID_FORM_PILIH}">'
            + blok(COPY_BAGIAN_BARU, _kelas_ditampilkan(kelas, saran, batasi)) + catatan + '</form>')
    return ('<div class="hr-form-kelas">' + form + kartu_ulangi
            + blok(COPY_BAGIAN_TANTANGAN, osn, " osn", ID_FORM_PILIH)
            + (_info_plus(ada_ortu) if batasi else "")
            + f'<button type="submit" form="{ID_FORM_PILIH}" class="hr-tombol hr-mulai-besar">{_e(COPY_MULAI_SOAL)}</button></div>')


def _sapaan_pilih(saran: Optional[str]) -> str:
    """Satu maskot di layar pilih kelas: menyebut kelas saran bila ada dan dikenal, kalau tidak kalimat netral."""
    judul = _judul_tingkat(saran) if saran else ""
    if judul:
        return C.maskot_bicara("semangat", "Mulai dari ", judul, " ya, sesuai kelasmu.")
    return C.maskot_bicara("semangat", COPY_PILIH_NETRAL)


def _form_ganti(sesi: hs.SesiRingkas, token_ganti: str) -> str:
    """Tombol sekunder "Ganti latihan": hanya sesi dengan 0 jawaban (tidak ada jawaban yang hilang, tanpa confirm)."""
    return (f'<form method="post" action="{ALAMAT_GANTI}">'
            f'<input type="hidden" name="token" value="{_e(token_ganti)}">'
            f'<input type="hidden" name="sesi" value="{int(sesi.id)}">'
            f'<button type="submit" class="hr-tombol sekunder">{_e(COPY_GANTI)}</button></form>')


def _kartu_berjalan(sesi: hs.SesiRingkas, token_ganti: str = "") -> str:
    ganti = _form_ganti(sesi, token_ganti) if sesi.terjawab == 0 and token_ganti else ""
    persen = round(100 * sesi.terjawab / sesi.jumlah_soal) if sesi.jumlah_soal else 0
    return (f'<section class="hr-kartu hr-berjalan" aria-labelledby="judul-berjalan"><h2 id="judul-berjalan">Latihanmu masih berjalan</h2>'
            f'<p>{_e(_judul_tingkat(sesi.tingkat))} · {sesi.terjawab} dari {sesi.jumlah_soal} soal sudah kamu jawab</p>'
            f'<div class="hr-maju" aria-hidden="true"><i style="width:{persen}%"></i></div>'
            f'<a class="hr-tombol teal" href="{alamat_sesi(sesi.id, sesi.nomor_berikut)}">Lanjutkan</a>{ganti}</section>')


def teks_harga_ortu() -> str:
    """"Rp39.000/bulan", dihitung dari harga paket Bulanan yang berlaku (bukan ditulis tangan)."""
    paket = paket_dasar.paket_berlaku()[paket_dasar.PAKET_BULANAN]
    return "%s/bulan" % rupiah(paket.rupiah // paket.bulan)


def kartu_ajakan_langganan() -> str:
    """Kartu navy "Untuk Ayah/Bunda" di keadaan jatah habis: tautan ke halaman orang tua (K3: tanpa nominal).

    Harga dan tombol bayar hanya boleh tampil di halaman orang tua; di sini cukup ajakan netral + tautan.
    """
    return C.kartu_ajakan_ortu(ALAMAT_ORANG_TUA, COPY_TOMBOL_ORTU, "", poin=COPY_POIN_ORTU, level=2)


def _kartu_habis(ada_ortu: bool) -> str:
    banner = C.banner_umpan_balik(True, COPY_HABIS_JUDUL, "%s. %s" % (COPY_HABIS, COPY_HABIS_BESOK),
                                  pose="istirahat", level=2)
    return banner + (kartu_ajakan_langganan() if ada_ortu else "")


def _kartu_terkunci(kode: str) -> str:
    """Fase 7-1: tingkat dipasang guru, jadi anak tidak memilih kelas (tanpa kunci/malrule/diagnosis)."""
    judul = _judul_tingkat(kode)
    return (
        '<section class="hr-kartu" aria-labelledby="judul-terkunci"><h2 id="judul-terkunci">'
        'Tingkat Latihan Harian kamu diatur guru</h2>'
        f'<p>{_e(judul)}</p>'
        f'<form method="post" action="{ALAMAT_MULAI}"><input type="hidden" name="tingkat" value="{_e(kode)}">'
        '<button type="submit" class="hr-tombol">Mulai latihan</button></form></section>'
    )


def _tanpa_info_plus_ulangi(kartu_ulangi: str) -> str:
    """Buang kalimat keterangan Ulangi terkunci: di layar pilih kelas anak gratis kalimat umum Jagoan Plus (`_info_plus`)
    sudah ada di atas tombol, jadi kalimat itu tidak perlu tampil dua kali."""
    import ulangi_pages  # impor malas: ulangi_pages mengimpor modul ini di tingkat atas

    return kartu_ulangi.replace(ulangi_pages.info_plus(), "", 1)


def halaman_beranda(sesi_berjalan: Optional[hs.SesiRingkas], habis: bool, saran: Optional[str],
                    terakhir: Optional[str], ada_ortu: bool = True, token_ganti: str = "",
                    kunci: Optional[str] = None, kartu_ulangi: str = "", batasi_saran: bool = False,
                    skor_cek: Optional[int] = None) -> bytes:
    """Beranda tingkat ("satu pintu", mockup 2 Des): lanjutkan sesi berjalan, atau jatah habis, atau "Latihan baru"
    (pilih kelas dengan saran), lalu kartu "Ulangi soal salah" bila ada (`kartu_ulangi` = markup dari `ulangi_pages`).
    Di layar pilih kelas kartu Ulangi berada di antara daftar kelas dan Tantangan; di keadaan lain (sesi berjalan, jatah
    habis, terkunci guru) kartu ditempel sesudah badan.

    `ada_ortu` (halaman orang tua tersedia) hanya menentukan apakah kartu ajakan (jatah habis) dan tautan "Lihat paket"
    (penjelasan Jagoan Plus) tampil;
    tampilan saja, bukan gerbang akses. `token_ganti` membuka tombol "Ganti latihan" untuk sesi berjalan tanpa
    jawaban; kosong = tanpa tombol. `kunci` (F7-1) menyembunyikan daftar pilihan kelas. `batasi_saran` (P5 5c, anak gratis):
    hanya kelas saran yang punya tombol, sisanya berlabel Jagoan Plus; `skor_cek` menambah "N% dikuasai" di kartu saran.
    """
    if sesi_berjalan is not None:
        badan = _kartu_berjalan(sesi_berjalan, token_ganti)
    elif habis:
        badan = _kartu_habis(ada_ortu)
    elif kunci:
        badan = _kartu_terkunci(kunci)
    else:
        batasi = batasi_saran and ht.saran_dikenal_kode(saran) is not None
        ulangi_layar = _tanpa_info_plus_ulangi(kartu_ulangi) if batasi else kartu_ulangi
        badan = _sapaan_pilih(saran) + _daftar_tingkat(saran, terakhir, batasi, skor_cek, ada_ortu, ulangi_layar)
        kartu_ulangi = ""  # sudah berada di dalam layar pilih kelas, antara daftar kelas dan Tantangan
    isi = (f'<header><p class="hr-redup">LATIHAN HARIAN</p><h1>{COPY_JUDUL_BERANDA}</h1>'
           f'<p class="hr-redup">{_e(COPY_SUB_BERANDA)}</p></header>' + badan + kartu_ulangi)
    return dokumen(COPY_JUDUL, isi)


# --- soal ----------------------------------------------------------------------------------------

def _opsi_belum_dijawab(opsi: Sequence[str]) -> str:
    """Empat label seragam: hanya huruf dan teks yang berbeda; tanpa atribut yang menandai posisi atau kebenaran."""
    isi = "".join(
        f'<label class="hr-pilih"><input type="radio" name="pilihan" value="{h}" required>'
        f'<span class="hr-huruf">{h}</span><span class="hr-isi-pilihan">{pecahan.render(t)}</span></label>'
        for h, t in zip(hs.HURUF_PILIHAN, opsi))
    return f'<fieldset class="hr-pilihan"><legend>Pilih satu jawaban</legend>{isi}</fieldset>'


def _opsi_terkunci(opsi: Sequence[str], umpan: hs.UmpanBalik) -> str:
    butir = []
    for i, (h, t) in enumerate(zip(hs.HURUF_PILIHAN, opsi)):
        if i == umpan.kunci_indeks:
            kelas, tanda = "benar", "Jawaban benar" if i != umpan.pilihan else "Jawabanmu, benar"
        elif i == umpan.pilihan:
            kelas, tanda = "salah", "Jawabanmu"
        else:
            kelas, tanda = "diam", ""
        label = f'<span class="hr-tanda">{_e(tanda)}</span>' if tanda else ""
        butir.append(f'<div class="hr-pilih {kelas}"><span class="hr-huruf">{h}</span>'
                     f'<span class="hr-isi-pilihan">{pecahan.render(t)}</span>{label}</div>')
    return f'<div class="hr-pilihan" role="group" aria-label="Pilihan jawaban, sudah terkunci">{"".join(butir)}</div>'


# Beruntun dalam satu sesi (keputusan 24 Nov 2026): 3 betul berturut-turut = terkejut senang,
# 2 belum tepat berturut-turut = menyemangati; selain itu pose biasa.
AMBANG_BETUL_BERUNTUN = 3
AMBANG_SALAH_BERUNTUN = 2


def _banner_umpan(umpan: hs.UmpanBalik, beruntun: int = 1) -> str:
    """Satu-satunya maskot layar soal terjawab. Betul = hijau; belum tepat = hangat (bukan merah)."""
    if umpan.benar:
        huruf = hs.HURUF_PILIHAN[umpan.pilihan]
        if beruntun >= AMBANG_BETUL_BERUNTUN:
            teks = "Jawabanmu %s tepat. Sudah %d betul berturut-turut!" % (huruf, beruntun)
            return C.banner_umpan_balik(True, "Benar!", teks, pose="terkejut", level=2)
        return C.banner_umpan_balik(True, "Benar!", "Jawabanmu %s tepat. Hebat!" % huruf, level=2)
    if beruntun >= AMBANG_SALAH_BERUNTUN:
        return C.banner_umpan_balik(False, "Belum tepat, tidak apa-apa.", "Terus semangat, kamu pasti bisa. Yuk lihat caranya.",
                                    pose="menyemangati", level=2)
    return C.banner_umpan_balik(False, "Belum tepat, tidak apa-apa.", "Yuk lihat caranya.", pose="memeriksa", level=2)


def _cara_dan_lanjut(umpan: hs.UmpanBalik, nomor: int, jumlah: int, sesi_id: int, rute: Rute = RUTE_HARIAN) -> str:
    cara = ('<section class="hr-cara" aria-labelledby="judul-cara"><h2 id="judul-cara" class="hr-cara-judul">Cara mengerjakannya</h2>'
            f'<div>{pecahan.render(umpan.pembahasan).replace(chr(10), "<br>")}</div></section>')
    if nomor < jumlah:
        lanjut = f'<a class="hr-tombol" href="{rute.sesi(sesi_id, nomor + 1)}">Soal berikutnya</a>'
    else:
        lanjut = f'<a class="hr-tombol" href="{rute.ringkasan(sesi_id)}">Lihat hasilku</a>'
    return cara + f'<div class="hr-aksi">{lanjut}</div>'


def halaman_soal(sesi_id: int, tingkat_kode: str, soal: hs.SoalAnak, umpan: Optional[hs.UmpanBalik],
                 terjawab: int, beruntun: int = 1, *, rute: Rute = RUTE_HARIAN) -> bytes:
    """Satu soal. Tanpa `umpan`: form pilih-lalu-periksa tanpa kunci/pembahasan. Dengan `umpan`: terkunci + pembahasan.

    `rute` memilih alamat jawab/lanjut/tutup (sesi Ulangi soal salah memakai layar yang sama, P5 5b)."""
    penyajian = visual_renderer.render_pertanyaan(soal.penyajian, gaya="stitch", namespace="h%d" % soal.nomor)
    if umpan is None:
        bawah = (f'<form method="post" action="{rute.jawab(sesi_id)}">'
                 f'<input type="hidden" name="no" value="{soal.nomor}">'
                 f'{_opsi_belum_dijawab(soal.opsi)}'
                 '<div class="hr-aksi"><button type="submit" class="hr-tombol">Periksa jawabanku</button></div></form>')
    else:
        bawah = (_banner_umpan(umpan, beruntun) + _opsi_terkunci(soal.opsi, umpan)
                 + _cara_dan_lanjut(umpan, soal.nomor, soal.jumlah, sesi_id, rute))
    info = " · ".join(x for x in (rute.judul or _judul_tingkat(tingkat_kode),
                                  "Soal %d dari %d" % (soal.nomor, soal.jumlah)) if x)
    sudah = min(max(terjawab, 0), soal.jumlah)
    isi = (f'<header><p class="hr-redup hr-info">{_e(info)}</p></header>'
           f'{C.progres_soal(sudah, soal.nomor, soal.jumlah)}'
           f'<section class="hr-kartu"><h1 class="hr-sr">Soal {soal.nomor}</h1><div class="hr-soal">{penyajian}</div></section>'
           f'{bawah}')
    return dokumen("Soal %d" % soal.nomor, isi, MS.aksi_topbar(rute.tutup, "Tutup"))


# --- ringkasan -----------------------------------------------------------------------------------

COPY_SELESAI = "Latihan selesai!"
JUMLAH_KONFETI = 8  # konfeti statis hiasan (sama dengan hero lama)


def _kartu_skor(benar: int, jumlah: int) -> str:
    """Kartu putih skor (mockup 2 Des, layar 4): deretan titik (terisi = benar) dan "N/M soal benar". Tanpa peringkat."""
    if jumlah < 1 or not 0 <= benar <= jumlah:
        raise ValueError(f"skor tidak sah: benar={benar!r} jumlah={jumlah!r}")
    titik = "".join(f'<i class="{"ceria-isi" if n < benar else ""}"></i>' for n in range(jumlah))
    return (f'<div class="hr-skor"><div class="ceria-bintang" aria-hidden="true">{titik}</div>'
            f'<p><b>{benar}/{jumlah}</b><small>soal benar</small></p></div>')


def _semangat(benar: int, jumlah: int) -> str:
    if benar == jumlah:
        return "Sempurna! Semua jawabanmu benar."
    if benar * 10 >= jumlah * 7:
        return "Bagus sekali! Terus berlatih, ya."
    if benar * 10 >= jumlah * 4:
        return "Lumayan! Soal yang belum tepat bisa kamu coba lagi besok."
    return "Tidak apa-apa. Setiap latihan bikin kamu makin paham."


def _kalimat_ulangi(salah: int, boleh_ulangi: bool = True) -> str:
    """Mockup layar 4: soal yang belum tepat otomatis masuk Ulangi soal salah. Dipanggil hanya bila sakelar hidup.

    Anak yang belum boleh memakai Ulangi (belum berlangganan) tetap diberi tahu soalnya disimpan, tanpa janji "coba lagi
    besok" dan tanpa nominal harga."""
    if salah <= 0:
        return ""
    if not boleh_ulangi:
        return (f'<p class="hr-ulangi-info">{salah} soal yang belum tepat disimpan di <b>Ulangi soal salah</b>. '
                'Bisa dibuka setelah Ayah/Bunda berlangganan Latihan Harian.</p>')
    return f'<p class="hr-ulangi-info">{salah} soal yang belum tepat masuk ke <b>Ulangi soal salah</b>. Coba lagi besok dengan angka baru.</p>'


def _aksi_ringkasan(jatah_habis: bool) -> str:
    """Tombol akhir ringkasan: "Latihan lagi" + "Kembali ke beranda" (sekunder); jatah habis = hanya "Kembali ke beranda"
    sebagai tombol utama, supaya tidak mengarahkan anak ke layar yang tidak bisa dipakai lagi hari ini."""
    if jatah_habis:
        return '<div class="hr-aksi"><a class="hr-tombol" href="/murid">Kembali ke beranda</a></div>'
    return (f'<div class="hr-aksi"><a class="hr-tombol" href="{ALAMAT_AWAL}">Latihan lagi</a>'
            '<a class="hr-tombol sekunder" href="/murid">Kembali ke beranda</a></div>')


def halaman_ringkasan(ringkas: hs.RingkasanSesi, tampil_ajakan_ortu: bool = False, ulangi_aktif: bool = False, *,
                      judul: str = "", kalimat_ulangi: str = "", jatah_habis: bool = False,
                      boleh_ulangi: bool = True) -> bytes:
    """Hasil satu sesi: jumlah benar dari jumlah soal. Tanpa peringkat, tanpa perbandingan dengan anak lain.

    `tampil_ajakan_ortu` (dihitung pemanggil: halaman orang tua tersedia dan anak belum tanpa batas) hanya
    menampilkan kartu ajakan; tampilan saja, bukan gerbang akses. `ulangi_aktif` (dihitung
    pemanggil) menambah satu kalimat jumlah soal yang belum tepat; tanpa baris XP/streak (keputusan 30 Nov 2026).
    Sesi Ulangi memakai layar ini juga: `judul` menggantikan judul tingkat dan `kalimat_ulangi` (sisa antrean) menggantikan
    kalimat jumlah soal belum tepat. `jatah_habis` (dihitung pemanggil dari `hs.kuota`): "Latihan lagi" tidak tampil dan
    "Kembali ke beranda" menjadi tombol utama. `boleh_ulangi` (dihitung pemanggil, predikat langganan yang sama dengan
    kartu Ulangi di layar awal) memilih versi kalimat Ulangi; keduanya hanya tampilan.
    """
    rendah = ringkas.benar * 10 < ringkas.jumlah_soal * 4
    # Skor rendah: pose sedih yang hangat, tanpa konfeti dan tanpa "kerja bagus" berlebihan.
    sapa = (C.maskot_bicara("sedih", "Sesi ini ", "selesai", ". Kamu sudah mencoba, itu yang penting.") if rendah
            else C.maskot_bicara("merayakan", "Sesi ini ", "selesai", "! Kerja bagus."))
    konfeti = "" if rendah else f'<div class="ceria-konfeti" aria-hidden="true">{"<i></i>" * JUMLAH_KONFETI}</div>'
    isi = (f'<header class="hr-selesai-kepala"><h1>{_e(COPY_SELESAI)}</h1>'
           f'<p class="hr-redup">{_e(judul or _judul_tingkat(ringkas.tingkat))}</p></header>'
           f'<div class="hr-rayakan">{konfeti}{sapa}</div>'
           + _kartu_skor(ringkas.benar, ringkas.jumlah_soal)
           + f'<p class="hr-semangat">{_e(_semangat(ringkas.benar, ringkas.jumlah_soal))}</p>'
           + (kalimat_ulangi or (_kalimat_ulangi(ringkas.jumlah_soal - ringkas.benar, boleh_ulangi) if ulangi_aktif else ""))
           + _aksi_ringkasan(jatah_habis)
           + (kartu_ajakan_langganan() if tampil_ajakan_ortu else ""))
    return dokumen("Latihan selesai", isi)


def halaman_gagal_siapkan() -> bytes:
    isi = (f'<section class="hr-kartu hr-gagal"><span class="hr-ikon-gagal" aria-hidden="true">!</span>'
           f'<h1>{COPY_TIDAK_BISA_SIAP}</h1><p>Coba lagi nanti, ya.</p>'
           f'<a class="hr-tombol" href="{ALAMAT_AWAL}">Kembali</a></section>')
    return dokumen(COPY_TIDAK_BISA_SIAP, isi)


# --- kartu beranda murid dan blok halaman orang tua --------------------------------------------

def _indeks_hari(pekan: Sequence[tuple]) -> set:
    """Indeks hari (0 = Senin) pada `pekan` yang ada latihan, untuk `titik_hari`."""
    return {datetime.date.fromisoformat(tanggal).weekday() for tanggal, ada in pekan if ada}


def kartu_beruntun(jumlah: int) -> str:
    """Kartu "N hari beruntun" (E2, keputusan Pemilik 30 Nov 2026: streak saja; target/bonus ada di `xp_bonus`)."""
    if jumlah < 1:
        return ""
    return (f'<section class="murid-latihan-lain-st" aria-labelledby="judul-beruntun">'
            '<div class="murid-kepala-bagian-st"><h2 id="judul-beruntun">Hari beruntun</h2></div>'
            f'<div class="st-kartu hr-kartu-beranda murid-buka-st"><span class="murid-ik-st murid-ik-api-st">{ikon_beranda.API}</span>'
            f'<div><p class="hr-kelas">{jumlah} hari beruntun</p>'
            '<p>Latihan tiap hari, sekecil apa pun, bikin kamu makin jago.</p></div></div></section>')


def kartu_beranda(sesi_berjalan: Optional[hs.SesiRingkas], terakhir: Optional[str], habis: bool,
                  pekan: Sequence[tuple]) -> str:
    """Kartu "Latihan Harian" di beranda murid: kelas terpilih, hari latihan pekan ini (titik), tombol Mulai/Lanjut.

    Tanpa tautan ke halaman orang tua (beranda murid punya tepat satu). Sesi berjalan tanpa jawaban diberi tautan kecil
    "Ganti latihan" ke halaman harian; aksinya sendiri hanya form di halaman itu (satu entry point). CSS komponen ceria
    (titik hari) dimuat oleh halaman pemanggil lewat `playful_style.GAYA_CERIA`.
    """
    if sesi_berjalan is not None:
        tingkat, tombol, teks = sesi_berjalan.tingkat, ("Lanjutkan", alamat_sesi(sesi_berjalan.id, sesi_berjalan.nomor_berikut)), \
            "Latihanmu masih berjalan."
    else:
        tingkat = terakhir
        teks = "Jatah latihan gratis hari ini sudah dipakai." if habis else "10 soal pilihan ganda, langsung tahu benar atau salah."
        tombol = ("Lihat latihan", ALAMAT_AWAL) if habis else ("Mulai latihan", ALAMAT_AWAL)
    ganti = (f'<a class="hr-tautan-sekunder" href="{ALAMAT_AWAL}">{_e(COPY_GANTI_TAUTAN)}</a>'
             if sesi_berjalan is not None and sesi_berjalan.terjawab == 0 else "")
    nama = _judul_tingkat(tingkat) if tingkat else "Pilih kelasmu"
    return (f'<style>{harian_style.GAYA_KARTU}</style>'
            '<section class="murid-latihan-lain-st" aria-labelledby="judul-harian" style="margin-block-end: 1rem">'
            f'<div class="murid-kepala-bagian-st"><h2 id="judul-harian">{COPY_JUDUL}</h2></div>'
            f'<div class="st-kartu hr-kartu-beranda"><p class="hr-kelas">{_e(nama)}</p><p>{_e(teks)}</p>'
            f'{C.titik_hari(_indeks_hari(pekan), latar="krem")}'
            f'<a class="hr-tombol" href="{tombol[1]}">{_e(tombol[0])}</a>{ganti}</div></section>')


def kartu_tantangan_osn() -> str:
    """Kartu "Tantangan OSN" di beranda anak tanpa les: satu tautan ke alur Latihan Harian yang memuat Tantangan OSN."""
    return ('<section class="murid-latihan-lain-st" aria-labelledby="judul-osn-harian" style="margin-block-end: 1rem">'
            f'<div class="st-kartu hr-kartu-beranda"><p class="hr-kelas" id="judul-osn-harian">{_e(COPY_TANTANGAN_OSN)}</p>'
            f'<a class="hr-tombol" href="{ALAMAT_AWAL}">Lihat Tantangan OSN</a></div></section>')


def kartu_ringkas_les(terakhir: Optional[str], pekan: Sequence[tuple]) -> str:
    """Kartu "Latihan Harian" ringkas satu baris untuk beranda les: tingkat + hari minggu ini + tautan Latihan →."""
    tingkat = None
    if terakhir:
        try:
            tingkat = ht.ambil_tingkat(terakhir)
        except KeyError:
            tingkat = None
    if tingkat is None:
        label_tingkat = "Belum pilih tingkat"
    elif tingkat.kelas is not None:
        label_tingkat = f"Tingkat {tingkat.kelas}"
    else:
        label_tingkat = tingkat.judul
    hari_aktif = sum(1 for _, ada in pekan if ada)
    sub = f"{label_tingkat} · {hari_aktif} hari minggu ini"
    return (f'<div class="la-lh"><span><b>{_e(COPY_JUDUL)}</b>{_e(sub)}</span>'
            f'<a href="{ALAMAT_AWAL}">Latihan →</a></div>')


def teks_persen_tepat(ringkas: hs.RingkasanHarian) -> str:
    """"87%" atau "-" bila belum ada soal dikerjakan; dipakai kartu ringkasan halaman Ayah/Bunda."""
    return "-" if ringkas.persen_benar is None else "%d%%" % ringkas.persen_benar


def blok_orang_tua(ringkas: hs.RingkasanHarian, xp=None, ajakan: str = "") -> str:
    """Kartu ringkasan halaman orang tua (mockup V1/V2, 17 Des 2026): kepala + chip, tujuh hari, cincin dan dua angka.

    Sudah pernah berlatih: chip = kelas terakhir (hilang bila kosong), deret 7 hari, lalu cincin persen tepat dan angka
    hari latihan serta soal dikerjakan. Belum pernah: tujuh hari kosong dan satu baris kecil, tanpa cincin dan angka.
    `ajakan` = markup tambahan di dalam kartu yang sama (tombol "tanpa batas" dari
    `harian_langganan_pages.tombol_tanpa_batas`, hanya untuk anak belum berlangganan); adanya ajakan di keadaan
    kosong menambah chip hijau "Gratis 1 sesi per hari". Data `hari` = 7 hari terakhir, bukan pekan kalender.
    CSS kartu ada di `orang_tua_style_mockup`; halaman pemanggil tidak perlu `GAYA_CERIA` untuk kartu ini.
    """
    if ringkas.tingkat_terakhir is None and ringkas.soal_dikerjakan == 0:
        kepala = V.kepala(COPY_JUDUL, V.COPY_CHIP_GRATIS if ajakan else "", chip_hijau=True)
        isi = V.keadaan_kosong()
    else:
        kepala = V.kepala(COPY_JUDUL, _judul_tingkat(ringkas.tingkat_terakhir or ""))
        isi = (V.deret_hari(_indeks_hari(ringkas.hari)) + V.keterangan_rentang()
               + V.baris_ringkasan(ringkas.persen_benar, teks_persen_tepat(ringkas), ringkas.jumlah_hari,
                                   ringkas.soal_dikerjakan))
    import xp_level
    return (f'<section class="ortu-kartu-st" id="ortu-harian">{kepala}{isi}'
            f'{ajakan}{xp_level.baris_orang_tua(xp)}</section>')
