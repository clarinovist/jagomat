"""Kartu Peta Kemampuan dan kelas di halaman orang tua sesuai mockup "Harga Peta Kemampuan" Usulan A (27 Nov 2026).

Renderer MURNI (tanpa DB). Sebelum bayar: kartu navy menyambung ke hasil cek (skor + materi yang perlu diperkuat),
harga sekali bayar sebagai angka terbesar, empat manfaat (tiga bila paket kelas sudah aktif), jalur Cek gratis ->
Peta Kemampuan -> Kelas, SATU tombol koral. Setelah lunas: kartu putih Peta (lencana, fokus pertama dari Peta terbit,
buka laporan) lalu kartu navy
"Belajar dengan guru" dengan harga kelas dicoret menjadi harga setelah potongan (hanya bila potongan benar-benar aktif:
nominal Peta terbaca DAN voucher aktif; selain itu harga apa adanya, tanpa menebak). Semua nilai dinamis di-escape.
"""
from __future__ import annotations

import html
import urllib.parse
from typing import Mapping, Optional, Sequence

import orang_tua_pintu as pintu
import paket_belajar_katalog as katalog

COPY_LANGKAH_UNTUK = "Langkah berikutnya untuk %s"
COPY_MANFAAT = ("Penguasaan per materi, bukan cuma skor", "Pola salah yang paling sering muncul",
                "Urutan materi yang perlu dilatih dulu")
COPY_MANFAAT_POTONGAN = "Jadi potongan %s saat lanjut kelas"
COPY_JALUR = ("Cek gratis", "Peta Kemampuan", "Kelas private / Mini Class")
COPY_KELAS_KECIL_JUDUL = "Kelas private atau Mini Class"
COPY_KELAS_KECIL_POTONGAN = "Potongan %s setelah beli Peta Kemampuan"
COPY_KELAS_KECIL_TOMBOL = "Lihat kelas"
COPY_PILIH_KELOMPOK = ("Pilih kelompok belajar untuk %s.", "Pilih kelompok")  # Mini: kalimat, teks tombol (F4)
COPY_PILIH_JADWAL = ("Pilih jadwal belajar untuk %s.", "Pilih jadwal")  # Private (F4)
COPY_GURU_JUDUL = "Belajar dengan guru"
COPY_KELAS_AKTIF_ALIS = "Kelas sedang diikuti"
COPY_PAKET_AKTIF_LENCANA = "Paket aktif"
COPY_POTONGAN_AKTIF = "Potongan %s sudah aktif"
COPY_HARGA_TERMASUK = "Harga sudah termasuk potongan %s. Belajar online."
COPY_DESKRIPSI = {"private": "1 guru untuk %s saja", "mini": "Kelas kecil, maksimal %d anak"}


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


# Indeks langkah (0-based di COPY_JALUR) yang sudah selesai untuk tiap keadaan kartu.
JALUR_SEBELUM_BAYAR = frozenset({0})  # Cek ✓
JALUR_SEBELUM_BAYAR_PAKET = frozenset({0, 2})  # Cek ✓, Kelas ✓: paket kelas aktif walau Peta belum dibeli (F1)
JALUR_LUNAS = frozenset({0, 1})  # Cek ✓, Peta ✓
JALUR_LUNAS_PAKET = frozenset({0, 1, 2})  # Cek ✓, Peta ✓, Kelas ✓


def _jalur(selesai: frozenset) -> str:
    """Tiga langkah dari `COPY_JALUR`; indeks di `selesai` bercentang, sisanya bernomor."""
    butir = "".join('<li class="ortu-jalur-%s"><span aria-hidden="true">%s</span>%s</li>'
                    % ("selesai" if i in selesai else "nanti", "&#10003;" if i in selesai else i + 1, _e(teks))
                    for i, teks in enumerate(COPY_JALUR))
    return '<ol class="ortu-jalur-st" aria-label="Langkah">%s</ol>' % butir


def kalimat_hasil(hasil: Mapping, nama_perlu: Optional[str]) -> str:
    """'Skor 25 baru gambaran awal. ...' bila cek selesai; '' bila belum."""
    if hasil.get("status") != "selesai":
        return ""
    if nama_perlu:
        return ("Skor %d baru gambaran awal. Peta Kemampuan menunjukkan kenapa %s sering salah dan apa yang perlu "
                "dilatih dulu." % (int(hasil["skor"]), nama_perlu))
    return ("Skor %d baru gambaran awal. Peta Kemampuan menunjukkan materi yang sudah kuat dan apa yang perlu dilatih "
            "dulu." % int(hasil["skor"]))


def kartu_sebelum_bayar(*, nama_anak: str, kalimat: str, harga: str, href: str, teks_tombol: str, judul: str,
                        harga_sub: str, tidak_kembali: str, lencana_html: str = "", status_html: str = "",
                        token: Optional[str] = None, aksi_pesan: str = "", baca_saja: bool = False,
                        nomor_wa: str = "", paket_aktif: Optional[Mapping] = None) -> str:
    """Kartu gelap sebelum bayar. `token` None: tombol tautan GET ke `href` (status/Pembayaran). `token` ada (belum ada
    pesanan, akun anak): tombol jadi form POST ke `aksi_pesan` dengan satu field `token`, teks dan gaya sama.
    `paket_aktif` (F1, D1): paket kelas sudah aktif walau Peta belum dibeli; langkah Kelas ikut bercentang dan butir
    potongan Peta tidak ditampilkan."""
    dengan_paket = paket_aktif is not None
    poin = list(COPY_MANFAAT) + ([] if dengan_paket else [COPY_MANFAAT_POTONGAN % harga])
    langkah_selesai = JALUR_SEBELUM_BAYAR_PAKET if dengan_paket else JALUR_SEBELUM_BAYAR
    daftar = "".join("<li>%s</li>" % _e(p) for p in poin)
    return ('<section class="ceria-ortu ortu-pesanan-st" id="ortu-pesanan">%s%s<p class="ceria-alis">%s</p>'
            '<h2 class="ceria-judul">%s</h2>%s<p class="ortu-harga-st"><b>%s</b> sekali bayar</p><p>%s</p>'
            '<ul class="ceria-centang">%s</ul>%s%s'
            '<p class="ortu-tidak-kembali-st">%s</p></section>'
            % (lencana_html, status_html, _e(COPY_LANGKAH_UNTUK % (nama_anak or "anak")), _e(judul),
               ('<p>%s</p>' % _e(kalimat)) if kalimat else "", _e(harga), _e(harga_sub), daftar, _jalur(langkah_selesai),
               _tombol(href, teks_tombol, token, aksi_pesan, baca_saja=baca_saja, nomor_wa=nomor_wa),
               _e(tidak_kembali)))


def _tombol(href: str, teks: str, token: Optional[str], aksi_pesan: str, *, baca_saja: bool = False,
            nomor_wa: str = "") -> str:
    if token is None:
        return pintu.tautan_akun(href, teks, baca_saja=baca_saja, nomor_wa=nomor_wa, gaya="ceria-tombol")
    return ('<form method="post" action="%s" class="ortu-pesan-form-st"><input type="hidden" name="token" value="%s">'
            '<button type="submit" class="ceria-tombol">%s</button></form>' % (_e(aksi_pesan), _e(token), _e(teks)))


def kartu_kelas_kecil(href: str, harga_peta: str, *, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Sebelum bayar: kartu teal kecil di bawah kartu Peta, satu tautan ke pilih paket."""
    tombol = pintu.tautan_akun(href, COPY_KELAS_KECIL_TOMBOL + " →", baca_saja=baca_saja, nomor_wa=nomor_wa,
                               gaya="ortu-tautan-st")
    return ('<section class="ortu-kartu-st ortu-kelas-kecil-st" id="ortu-paket"><p class="ortu-alis-teal-st">%s</p>'
            '<h2>%s</h2><p>%s</p>%s</section>'
            % (_e(COPY_GURU_JUDUL), _e(COPY_KELAS_KECIL_JUDUL), _e(COPY_KELAS_KECIL_POTONGAN % harga_peta), tombol))


def fokus(peta) -> Sequence[str]:
    """Urutan materi perlu dilatih dari laporan Peta terbit; () bila tidak ada."""
    if not peta or not isinstance(peta.get("isi"), dict):
        return ()
    return tuple(peta["isi"].get("perlu_dilatih") or ())


def kalimat_fokus(urutan: Sequence[str]) -> str:
    if not urutan:
        return ""
    return "Fokus pertama: %s" % urutan[0] + (", lalu %s." % urutan[1] if len(urutan) > 1 else ".")


PANAH_OPSI = '<span class="ortu-opsi-panah-st" aria-hidden="true">&rsaquo;</span>'


def _href_kode(href_ringkasan: str, kode: str) -> str:
    """Tautan ringkasan satu kelas: `href_ringkasan?kode=<kode>`; kode dari katalog, tetap di-quote."""
    return "%s?kode=%s" % (href_ringkasan, urllib.parse.quote(kode))


def _opsi(nama: str, deskripsi: str, menit: str, harga: Optional[int], potongan: Optional[int], rupiah,
          href: str = "") -> str:
    """Satu opsi kelas: div statis, atau tautan ke ringkasan kelas bila `href` diisi (jalur akun)."""
    if harga is None:
        angka = ""
    elif potongan:
        angka = ('<span class="ortu-harga-kelas-st"><s>%s</s> <b>%s</b></span>'
                 % (_e(rupiah(harga)), _e(rupiah(max(harga - potongan, 0)))))
    else:
        angka = '<span class="ortu-harga-kelas-st"><b>%s</b></span>' % _e(rupiah(harga))
    isi = '<b>%s</b><span>%s &middot; %s</span>%s' % (_e(nama), _e(deskripsi), _e(menit), angka)
    if not href:
        return '<div class="ortu-opsi-kelas-st">%s</div>' % isi
    return '<a class="ortu-opsi-kelas-st ortu-opsi-tautan-st" href="%s">%s%s</a>' % (_e(href), isi, PANAH_OPSI)


def _baris_opsi(opsi: Sequence[Mapping], anak: str, potongan: Optional[int], rupiah, href_ringkasan: str,
                baca_saja: bool) -> str:
    """Opsi kelas Private dan Mini. Jalur akun: tiap opsi menaut ke ringkasannya; jalur tautan: tetap div statis."""
    baris = []
    for o in opsi:
        deskripsi = (COPY_DESKRIPSI["private"] % anak if o["kode"] == "private"
                     else COPY_DESKRIPSI["mini"] % o.get("kuota", 5))
        href = "" if baca_saja else _href_kode(href_ringkasan, o["kode"])
        baris.append(_opsi(o["nama"], deskripsi, o["menit_teks"], o["harga"], potongan, rupiah, href=href))
    return "".join(baris)


def _awal_guru(anak: str, urutan: Sequence[str]) -> str:
    """Kalimat 'Guru mulai dari ...' bila fokus dari Peta sudah ada."""
    return '<p>Guru mulai dari %s, sesuai Peta Kemampuan %s.</p>' % (_e(urutan[0]), _e(anak)) if urutan else ""


def _pilih_kelompok(paket_aktif: Mapping, anak: str, *, baca_saja: bool, nomor_wa: str) -> str:
    """Satu kalimat status dan satu tombol pilih kelompok (Mini) atau pilih jadwal (Private) bila paket lunas belum
    berpenempatan (F4). Tanpa `pilih` pada paket_aktif: kosong."""
    pilih = paket_aktif.get("pilih")
    if not pilih:
        return ""
    kalimat, teks = COPY_PILIH_JADWAL if pilih["kode"] == katalog.KODE_PRIVATE else COPY_PILIH_KELOMPOK
    tombol = pintu.tautan_akun(pilih["href"], teks, baca_saja=baca_saja, nomor_wa=nomor_wa, gaya="ceria-tombol")
    return '<p>%s</p>%s' % (_e(kalimat % anak), tombol)


def _ringkas_paket(paket: Mapping) -> str:
    rincian = '<span>%s</span>' % _e(paket["rincian"]) if paket.get("rincian") else ""
    return '<div class="ortu-opsi-kelas-st"><b>Paket %s</b>%s</div>' % (_e(paket["nama"]), rincian)


def kartu_paket_aktif(*, nama_anak: str, urutan: Sequence[str], paket_aktif: Mapping, dengan_jalur: bool = True,
                      baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Kartu navy 'Kelas sedang diikuti' untuk paket kelas yang aktif (F4). `paket_aktif["pilih"]` = {kode, href} hanya
    bila paket lunas belum berpenempatan. `dengan_jalur` False di kartu sebelum bayar: jalur sudah ada di kartu Peta."""
    anak = nama_anak or "anak"
    lencana = '<span class="ceria-lencana ceria-lencana-hijau">%s</span>' % _e(COPY_PAKET_AKTIF_LENCANA)
    semua = (paket_aktif,) + tuple(paket_aktif.get("lain", ()))  # dua paket lunas tampil keduanya (temuan uji 9 Des)
    ringkas = "".join(_ringkas_paket(p) for p in semua)
    pilih = "".join(_pilih_kelompok(p, anak, baca_saja=baca_saja, nomor_wa=nomor_wa) for p in semua)
    jalur = _jalur(JALUR_LUNAS_PAKET) if dengan_jalur else ""
    return ('<section class="ceria-ortu ortu-guru-st" id="ortu-belajar-guru"><p class="ceria-alis">%s</p>'
            '<h2 class="ceria-judul">%s</h2>%s%s<div class="ortu-kelas-st">%s</div>%s%s</section>'
            % (_e(COPY_KELAS_AKTIF_ALIS), _e(COPY_GURU_JUDUL), _awal_guru(anak, urutan), lencana, ringkas, pilih, jalur))


def kartu_belajar_guru(*, nama_anak: str, urutan: Sequence[str], opsi: Sequence[Mapping], potongan: Optional[int],
                       rupiah, href_ringkasan: str, teks_tombol: str, paket_aktif: Optional[Mapping] = None,
                       baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Setelah lunas: kartu navy utama. `opsi`: {kode, nama, harga, menit_teks}; `potongan` None = tidak aktif.
    Jalur akun: tiap opsi menaut ke `href_ringkasan?kode=<kode>` tanpa tombol. Jalur tautan (`baca_saja`): opsi statis
    dan satu tautan admin. `paket_aktif` (paket sudah dibeli): ringkasan paket dari `kartu_paket_aktif`,
    tanpa pilihan kelas."""
    anak = nama_anak or "anak"
    if paket_aktif is not None:
        return kartu_paket_aktif(nama_anak=anak, urutan=urutan, paket_aktif=paket_aktif, baca_saja=baca_saja,
                                 nomor_wa=nomor_wa)
    chip = ('<span class="ceria-lencana ceria-lencana-hijau">%s</span>' % _e(COPY_POTONGAN_AKTIF % rupiah(potongan))
            if potongan else "")
    baris = _baris_opsi(opsi, anak, potongan, rupiah, href_ringkasan, baca_saja)
    catatan = '<p class="ortu-tidak-kembali-st">%s</p>' % _e(COPY_HARGA_TERMASUK % rupiah(potongan)) if potongan else ""
    tombol = (pintu.tautan_akun(href_ringkasan, teks_tombol, baca_saja=True, nomor_wa=nomor_wa, gaya="ceria-tombol")
              if baca_saja else "")
    return ('<section class="ceria-ortu ortu-guru-st" id="ortu-belajar-guru"><p class="ceria-alis">%s</p>'
            '<h2 class="ceria-judul">%s</h2>%s%s<div class="ortu-kelas-st">%s</div>%s'
            '%s%s</section>'
            % (_e(COPY_LANGKAH_UNTUK % anak), _e(COPY_GURU_JUDUL), _awal_guru(anak, urutan), chip, baris,
               _jalur(JALUR_LUNAS), tombol, catatan))
