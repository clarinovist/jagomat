"""Render kartu les halaman orang tua (C2): Les berikutnya, Paket, Paket selesai, dan Catatan les terakhir.

Murni render dari `orang_tua_kartu_les_baca.Les` dan dict catatan. Tanpa DB, tanpa form, tanpa tombol: hanya `<a>`
ke rute berlogin yang sudah ada (`/murid/paket/pilih`) atau ke WhatsApp admin (pesan siap kirim berisi kode murid, kelas, dan nama paket; tanpa nama anak atau guru).
Semua nilai dinamis di-escape. Catatan ditulis sebagai "Guru" (tanpa nama guru).
"""
from __future__ import annotations

import html
import urllib.parse
from datetime import datetime

import format_tanggal
import kelas_pages
import orang_tua_kartu_les_baca as baca
import orang_tua_pintu as pintu
import paket_belajar_katalog as katalog
import playful_components as C

RUTE_PILIH = kelas_pages.RUTE_PILIH
JUDUL_BERIKUTNYA = "Les berikutnya"
JUDUL_CATATAN = "Catatan les terakhir"
LABEL_LANJUT = "Lanjut ke paket berikutnya"
LABEL_GANTI_MINI = "Ganti ke Mini Class dengan admin"
LABEL_JEDA = "Jeda atau berhenti dulu dengan admin"
PESAN_GANTI_MINI = "Halo Admin Jagomat, saya ingin ganti ke Mini Class untuk anak dengan kode murid %s%s."
PESAN_JEDA = "Halo Admin Jagomat, saya ingin jeda atau berhenti dulu untuk anak dengan kode murid %s%s."
LABEL_GANTI_GURU = "Minta ganti guru"
PESAN_GANTI_GURU = "Halo Admin Jagomat, saya ingin minta ganti guru untuk anak dengan kode murid %s%s."
PESAN_KONSULTASI = ("Halo Admin Jagomat, saya ingin mengatur waktu Konsultasi 20 menit dengan Guru untuk anak dengan kode murid "
                    "%s. Hari dan jam yang cocok: ")
COPY_PILIHAN = "Pilihan lain"
COPY_LUNAS = "Lunas"
COPY_BERLANGSUNG = "Sedang berlangsung"
COPY_GURU = "Guru"
COPY_ANGKA_CEK_ULANG = "Angka pastinya terlihat setelah cek ulang."
JUDUL_CEK_ULANG = "Cek kemampuan ulang"
COPY_CEK_ULANG = "Ajak anak mengerjakan cek lagi. Hasilnya dibandingkan langsung dengan cek pertama."
LABEL_CEK_ULANG = "Mulai cek ulang"
COPY_CEK_ULANG_TAUTAN = "Minta anak membuka akunnya untuk cek ulang."
LABEL_HUBUNGI_ADMIN = "Hubungi admin lewat WhatsApp"
COPY_TIDAK_BISA_ULANG = "Sesi Mini Class tidak bisa dijadwal ulang sendiri."
COPY_RINGKASAN_MENYUSUL = "Ringkasan menyusul setelah guru mengisi catatan."
STATUS_TERLEWAT_TAMPIL = {"tidak_hadir": "tidak hadir", "izin": "izin"}
LABEL_PINDAH = {katalog.KODE_MINI: "Pindah kelompok atau jam dengan admin",
                katalog.KODE_PRIVATE: "Pindah jam private dengan admin"}
PESAN_PINDAH = {katalog.KODE_MINI: "pindah kelompok/jam Mini Class",
                katalog.KODE_PRIVATE: "pindah jam Private"}
MODE_TAMPIL = {katalog.MODE_ONLINE: "Online", katalog.MODE_OFFLINE: "Tatap muka"}
PEMISAH = " · "


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def _kartu(id_: str, isi: str, kelas: str = "") -> str:
    tambahan = f" {kelas}" if kelas else ""
    return f'<section class="ortu-kartu-st{tambahan}" id="{id_}">{isi}</section>'


def _hari_tanggal(waktu: datetime) -> str:
    tanggal = f"{waktu.day} {format_tanggal.BULAN_PENDEK[waktu.month - 1]}"
    return f"{baca.NAMA_HARI[waktu.weekday()]}, {tanggal}"


def _tautan_wa(href: str, label: str) -> str:
    return (f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(href)}" target="_blank" '
            f'rel="noopener noreferrer">{_e(label)} →</a>')


def rincian_anak(kelas, paket_nama: str) -> str:
    """Kelas sekolah dan nama paket dalam kurung, mis. " (Kelas 4, paket Private)"; "" bila keduanya kosong.

    Hanya kelas sekolah angka (dari profil belajar) dan nama paket katalog. Nama anak dan guru tidak pernah masuk.
    """
    bagian = []
    if type(kelas) is int:
        bagian.append(f"Kelas {kelas}")
    if paket_nama:
        bagian.append(f"paket {paket_nama}")
    return f" ({', '.join(bagian)})" if bagian else ""


def href_wa_ganti_paket(nomor_url: str, kode_murid, pesan: str, *, kelas, paket_nama: str) -> str:
    """Tautan WhatsApp admin untuk ganti ke Mini Class / jeda (pesan siap kirim): kode murid, kelas, dan nama paket.

    "" bila nomor dukungan belum diatur atau kode murid belum ada.
    """
    if not nomor_url or not kode_murid:
        return ""
    isi = pesan % (kode_murid, rincian_anak(kelas, paket_nama))
    return f"{nomor_url}?text={urllib.parse.quote(isi, safe='')}"


def _pilihan_lain(paket_kode: str, wa_admin: str = "", baca_saja: bool = False, nomor_wa: str = "",
                  kode_murid=None, *, kelas, paket_nama: str) -> str:
    """Pilihan lain: di akun murid tautan WhatsApp admin dengan pesan siap kirim (ganti ke Mini / jeda);
    di jalur tautan hanya satu tautan WhatsApp admin umum. Tanpa nomor/kode murid, tombolnya tidak tampil."""
    if baca_saja:
        if not wa_admin:
            return ""
        return (f'<div class="ortu-pilihan-st"><p>{_e(COPY_PILIHAN)}</p>'
                f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(wa_admin)}" target="_blank" '
                f'rel="noopener noreferrer">{_e(LABEL_HUBUNGI_ADMIN)} →</a></div>')
    pilihan = []
    if paket_kode == katalog.KODE_PRIVATE:
        pilihan.append((href_wa_ganti_paket(nomor_wa, kode_murid, PESAN_GANTI_MINI, kelas=kelas, paket_nama=paket_nama),
                        LABEL_GANTI_MINI))
    pilihan.append((href_wa_ganti_paket(nomor_wa, kode_murid, PESAN_JEDA, kelas=kelas, paket_nama=paket_nama),
                    LABEL_JEDA))
    tautan = [_tautan_wa(href, label) for href, label in pilihan if href]
    if not tautan:
        return ""
    return f'<div class="ortu-pilihan-st"><p>{_e(COPY_PILIHAN)}</p>{"".join(tautan)}</div>'


def kartu_les_berikutnya(les: baca.Les) -> str:
    sesi = les.berikutnya
    waktu = baca.wib(sesi["mulai"])
    mode = MODE_TAMPIL.get(les.mode, "")
    chip = f'<span class="ortu-chip-st">{_e(mode)}</span>' if mode else ""
    isi = [f"<h2>{_e(JUDUL_BERIKUTNYA)}</h2>",
           f'<p class="ortu-les-baris-st"><b>{_e(_hari_tanggal(waktu))}{_e(PEMISAH)}{waktu:%H.%M}</b>{chip}</p>',
           f"<p>Sesi {_e(sesi['ke'])} dari {_e(les.total)}</p>"]
    if sesi["berlangsung"]:
        isi.append(f"<p><b>{_e(COPY_BERLANGSUNG)}</b></p>")
    return _kartu("ortu-les-berikutnya", "".join(isi), "ortu-les-st")


def href_wa_pindah(nomor_url: str, kode_murid, paket_kode: str, *, kelas, paket_nama: str) -> str:
    """Tautan WhatsApp admin berisi pesan pindah (B2/P6): kode murid, kelas, dan nama paket; tanpa nama anak.

    "" bila nomor dukungan belum diatur, kode murid belum ada, atau paket tanpa pilihan pindah.
    """
    if not nomor_url or not kode_murid or paket_kode not in PESAN_PINDAH:
        return ""
    pesan = (f"Halo Admin Jagomat, saya ingin {PESAN_PINDAH[paket_kode]} untuk anak dengan kode murid "
             f"{kode_murid}{rincian_anak(kelas, paket_nama)}.")
    return f"{nomor_url}?text={urllib.parse.quote(pesan, safe='')}"


def _tautan_pindah(href: str, paket_kode: str) -> str:
    if not href:
        return ""
    return (f'<p><a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(href)}" target="_blank" '
            f'rel="noopener noreferrer">{_e(LABEL_PINDAH[paket_kode])} →</a></p>')


def href_wa_konsultasi(nomor_url: str, kode_murid) -> str:
    """Tautan WhatsApp admin untuk konsultasi Peta; tanpa kode murid = chat kosong supaya pintunya tetap ada."""
    if not nomor_url or not kode_murid:
        return nomor_url
    return f"{nomor_url}?text={urllib.parse.quote(PESAN_KONSULTASI % kode_murid, safe='')}"


def href_wa_ganti_guru(nomor_url: str, kode_murid, *, kelas, paket_nama: str) -> str:
    """Tautan WhatsApp admin "Minta ganti guru" (keputusan Pemilik 1 Des 2026): kode murid, kelas, dan nama paket."""
    if not nomor_url or not kode_murid:
        return ""
    isi = PESAN_GANTI_GURU % (kode_murid, rincian_anak(kelas, paket_nama))
    return f"{nomor_url}?text={urllib.parse.quote(isi, safe='')}"


def _tautan_ganti_guru(href: str) -> str:
    if not href:
        return ""
    return (f'<p><a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(href)}" target="_blank" '
            f'rel="noopener noreferrer">{_e(LABEL_GANTI_GURU)} →</a></p>')


def _ringkasan_terlewat(item: dict) -> str:
    ringkas = item["ringkasan"]
    if ringkas is None:
        return f"<p>{_e(COPY_RINGKASAN_MENYUSUL)}</p>"
    isi = ""
    if ringkas["materi"]:
        isi += "<ul>%s</ul>" % "".join(f"<li>{_e(m)}</li>" for m in ringkas["materi"])
    if ringkas["kelompok"]:
        isi += f"<p>Materi kelompok: {_e(ringkas['kelompok'])}</p>"
    return isi or f"<p>{_e(COPY_RINGKASAN_MENYUSUL)}</p>"


def _terlewat(daftar, nama_anak: str) -> str:
    """Sesi Mini terlewat: kalimat per sesi + <details> ringkasan materi kelompok (bukan catatan anak lain)."""
    if not daftar:
        return ""
    anak = nama_anak or "Anak"
    isi = []
    for item in daftar:
        status = STATUS_TERLEWAT_TAMPIL.get(item["status"], "tidak hadir")
        isi.append(f"<p>{_e(anak)} {_e(status)} {_e(_hari_tanggal(baca.wib(item['mulai'])))} (sesi {_e(item['ke'])}).</p>"
                   f"<details><summary>Lihat ringkasan materi sesi {_e(item['ke'])}</summary>"
                   f"{_ringkasan_terlewat(item)}</details>")
    isi.append(f'<p class="lg-kecil">{_e(COPY_TIDAK_BISA_ULANG)}</p>')
    return '<div class="ortu-terlewat-st">' + "".join(isi) + "</div>"


def _titik_sesi(selesai: int, total: int) -> str:
    """Batang bersegmen: satu segmen per sesi, yang selesai terisi (mockup 30 Nov 2026); hiasan, angkanya ada di teks."""
    segmen = "".join('<span class="ortu-isi-st"></span>' if i < selesai else "<span></span>" for i in range(total))
    return f'<div class="ortu-titik-sesi-st" aria-hidden="true">{segmen}</div>'


def kartu_paket(les: baca.Les, *, pilihan_lain: bool, kelas, nama_anak: str = "", wa_pindah: str = "",
                wa_ganti_guru: str = "", baca_saja: bool = False, nomor_wa: str = "", kode_murid=None) -> str:
    isi = [f'<div class="ortu-kepala-k-st"><h2>Paket {_e(les.paket_nama)}</h2>{C.lencana(COPY_LUNAS, "hijau")}</div>',
           _titik_sesi(les.sesi_selesai, les.total)]
    sisa = max(0, int(les.total) - int(les.sesi_selesai))
    baris = [f"<p>{_e(les.sesi_selesai)} dari {_e(les.total)} sesi selesai · Sisa {sisa} sesi</p>"]
    if les.jadwal_rutin:
        baris.append(f"<p>{_e(les.jadwal_rutin)}</p>")
    isi.append(f'<div class="ortu-baris-st">{"".join(baris)}</div>')
    if les.guru:
        isi.append(f"<p>Guru: {_e(les.guru)}</p>")
    if les.kelompok:
        anak = f" · {int(les.anggota_kelompok)} anak" if les.anggota_kelompok > 0 else ""
        isi.append(f"<p>Kelompok {_e(les.kelompok)}{anak}</p>")
    isi.append(_terlewat(les.terlewat, nama_anak))
    isi.append(_tautan_pindah(wa_pindah, les.paket_kode))
    isi.append(_tautan_ganti_guru(wa_ganti_guru))
    if pilihan_lain:
        isi.append(_pilihan_lain(les.paket_kode, wa_admin=wa_pindah, baca_saja=baca_saja,
                                 nomor_wa=nomor_wa, kode_murid=kode_murid,
                                 kelas=kelas, paket_nama=les.paket_nama))
    return _kartu("ortu-paket-les", "".join(isi))


def _perubahan(selesai: dict, nama_anak: str) -> str:
    """Bagian "Perubahan <anak> selama N sesi" dari fakta paket: hadir, materi jurnal guru, catatan akhir guru.

    Penilaian per materi (Belum dikuasai -> Sudah lancar) di mockup belum punya sumber data, jadi tidak dikarang;
    angkanya datang dari cek ulang.
    """
    anak = nama_anak or "anak"
    isi = [f"<h3>Perubahan {_e(anak)} selama {_e(selesai['total'])} sesi</h3>",
           f"<p>Hadir {_e(selesai['hadir'])} dari {_e(selesai['total'])} sesi.</p>"]
    if selesai["materi"]:
        isi.append("<p>Materi yang dilatih bersama guru:</p><ul>%s</ul>"
                   % "".join(f"<li>{_e(m)}</li>" for m in selesai["materi"]))
    if selesai["catatan_guru"]:
        isi.append(f'<p class="ortu-catatan-guru-st">{_e(selesai["catatan_guru"])}</p><p>{_e(COPY_GURU)}</p>')
    isi.append(f"<p>{_e(COPY_ANGKA_CEK_ULANG)}</p>")
    return '<div class="ortu-perubahan-st">' + "".join(isi) + "</div>"


def _cek_ulang(href, baca_saja: bool = False) -> str:
    if not href:
        if not baca_saja:
            return ""
        return (f'<div class="ortu-cek-ulang-st"><h3>{_e(JUDUL_CEK_ULANG)}</h3>'
                f'<p>{_e(COPY_CEK_ULANG_TAUTAN)}</p></div>')
    return (f'<div class="ortu-cek-ulang-st"><h3>{_e(JUDUL_CEK_ULANG)}</h3><p>{_e(COPY_CEK_ULANG)}</p>'
            f'<a class="ortu-tombol-st" href="{_e(href)}">{_e(LABEL_CEK_ULANG)}</a></div>')


def kartu_selesai(les: baca.Les, nama_anak: str, *, pilihan_lain: bool, kelas, selesai=None,
                  wa_pindah: str = "", baca_saja: bool = False, nomor_wa: str = "", kode_murid=None) -> str:
    """Layar paket selesai (8 dari 8): perubahan selama paket (bila terbaca), ajakan cek ulang, lanjut, pilihan lain."""
    isi = [f"<h2>Paket {_e(les.paket_nama)} selesai</h2>",
           f"<p>Selamat, Ayah/Bunda. {_e(nama_anak or 'Anak')} menyelesaikan {_e(les.total)} sesi.</p>"]
    if selesai:
        isi.append(_perubahan(selesai, nama_anak) + _cek_ulang(selesai.get("cek_ulang"), baca_saja))
    gaya_lanjut = "ortu-tombol-st ortu-tombol-pinggir-st" if selesai and selesai.get("cek_ulang") else "ortu-tombol-st"
    isi.append(pintu.tautan_akun(RUTE_PILIH, LABEL_LANJUT, baca_saja=baca_saja, nomor_wa=nomor_wa, gaya=gaya_lanjut))
    if pilihan_lain:
        isi.append(_pilihan_lain(les.paket_kode, wa_admin=wa_pindah, baca_saja=baca_saja,
                                 nomor_wa=nomor_wa, kode_murid=kode_murid,
                                 kelas=kelas, paket_nama=les.paket_nama))
    return _kartu("ortu-paket-selesai", "".join(isi))


def kartu_catatan(catatan: dict, nama_anak: str) -> str:
    """Catatan terkirim terbaru. Mini: materi kelompok + catatan khusus anak ini. Teks guru di-escape."""
    waktu = baca.wib(catatan["mulai"])
    isi = [f"<h2>{_e(JUDUL_CATATAN)}</h2>", f'<p class="ortu-kecil-st">Sesi {_e(catatan["ke"])} · {_e(_hari_tanggal(waktu))}</p>']
    if catatan["catatan_kelompok"] is not None:
        isi.append(f'<p class="ortu-kotak-st">Materi kelompok: {_e(catatan["catatan_kelompok"])}</p>')
        if catatan["catatan"]:
            isi.append(f'<p class="ortu-kotak-st ortu-kotak-anak-st">Catatan untuk {_e(nama_anak or "anak")}: '
                       f'{_e(catatan["catatan"])}</p>')
    else:
        if catatan["materi"]:
            isi.append(f'<p class="ortu-kotak-st">Materi: {_e("; ".join(catatan["materi"]))}</p>')
        if catatan["catatan"]:
            isi.append(f'<p class="ortu-catatan-isi-st">{_e(catatan["catatan"])}</p>')
    isi.append(f"<p>{_e(COPY_GURU)}</p>")
    return _kartu("ortu-catatan-les", "".join(isi))


def _bagian_paket(les: baca.Les, nama_anak: str, pilihan_lain: bool, selesai=None, wa_pindah: str = "",
                  wa_ganti_guru: str = "", baca_saja: bool = False, nomor_wa: str = "", kode_murid=None, *,
                  kelas) -> str:
    if les.selesai:
        return kartu_selesai(les, nama_anak, pilihan_lain=pilihan_lain, selesai=selesai,
                             wa_pindah=wa_pindah, baca_saja=baca_saja, nomor_wa=nomor_wa, kode_murid=kode_murid,
                             kelas=kelas)
    berikutnya = kartu_les_berikutnya(les) if les.berikutnya else ""
    return berikutnya + kartu_paket(les, pilihan_lain=pilihan_lain, nama_anak=nama_anak, wa_pindah=wa_pindah,
                                    wa_ganti_guru=wa_ganti_guru, baca_saja=baca_saja, nomor_wa=nomor_wa,
                                    kode_murid=kode_murid, kelas=kelas)


def blok(les, catatan, nama_anak: str, *, pilihan_lain: bool, kelas, selesai=None, nomor_wa: str = "",
         kode_murid=None, baca_saja: bool = False) -> str:
    """Seluruh kartu les untuk satu anak; "" bila tidak ada les dan tidak ada catatan.

    `nomor_wa` = URL wa.me dukungan (`support_settings`), `kode_murid` = kode anak; keduanya untuk tombol pindah.
    `kelas` = kelas sekolah anak (1-6) atau None; bersama kode murid dan nama paket, ia masuk pesan ke admin.
    `baca_saja` = jalur tautan: "Pilihan lain" hanya tautan WhatsApp admin, tanpa rute tulis.
    """
    wa = "" if les is None else href_wa_pindah(nomor_wa, kode_murid, les.paket_kode, kelas=kelas,
                                               paket_nama=les.paket_nama)
    wa_ganti = "" if les is None else href_wa_ganti_guru(nomor_wa, kode_murid, kelas=kelas,
                                                         paket_nama=les.paket_nama)
    bagian_les = "" if les is None else _bagian_paket(les, nama_anak, pilihan_lain, selesai, wa, wa_ganti, baca_saja,
                                                      nomor_wa, kode_murid, kelas=kelas)
    bagian_catatan = "" if catatan is None else kartu_catatan(catatan, nama_anak)
    return bagian_les + bagian_catatan
