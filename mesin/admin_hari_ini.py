"""Papan "Hari ini" (P1): pembaca baca-saja dan penyusun tampilan antrean harian.

Modul ini hanya membaca. Tiga kartu angka (K6) dihitung dari sumber yang sudah ada:

* **Pemasukan bulan ini** — baris `lunas` dari `admin_pembayaran_semua.baca` (Peta Kemampuan, Latihan
  Harian, Paket Belajar), dijumlahkan menurut bulan kalender WIB. Waktu lunas tiap jenis diambil dari
  sumber yang paling dekat dengan keputusan pembayaran: `pesanan_receipt`/`transfer_lunas` untuk Peta,
  `harian_akses.dibuat` untuk Latihan Harian, dan `kelas_akses.dibuat` untuk Paket Belajar (ketiganya
  adalah waktu admin menyetujui bukti, bukan waktu tagihan dibuat).
* **Paket aktif** — `MAX(kelas_akses.berakhir)` per (anak, paket) yang masih berjalan pada `sekarang`.
* **Paket habis ≤ 7 hari** — paket yang berakhir dalam 0 < sisa ≤ 7 hari (batas 7 ikut, 8 tidak).

Setiap sumber dibaca terpisah; sumber yang gagal berarti kartunya `None` (tampil "—" dan "belum
terbaca"), bukan nol. Antrean tidak ditambah atau dikurangi di sini: `admin_antrean.kumpulkan` tetap
satu-satunya pengumpul item, modul ini hanya mengelompokkan dan merender ulang tampilannya.

Tanpa JavaScript, tanpa warna hex (lihat `admin_style`/`design_tokens`), tanpa kontak orang tua.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import html
from typing import Iterable, Mapping, Optional, Sequence, Tuple

import admin_antrean
import admin_antrean_murid_baru
import admin_labels as L
import admin_pola
import admin_pembayaran_semua as bayar  # tetap diimpor: pengujian memasang galat pada bayar.baca lewat modul ini
import admin_pemasukan as pemasukan
import admin_transfer_menunggu as menunggu
import kelas_store
import paket_belajar_katalog as katalog
from pesanan_transfer_pages import rupiah

WIB = pemasukan.WIB
BATAS_HARI_PAKET = 7
DETIK_PER_HARI = 86_400
MAKS_BARIS_GRUP = 4
KARTU_GAGAL = "belum terbaca"
COPY_PEMASUKAN_KOSONG = "belum ada pembayaran lunas"
COPY_PAKET_KOSONG = "—"
JALUR_ANAK = "/admin?section=siswa"
JALUR_SAKELAR = "/admin/sakelar"
JALUR_PESANAN = "/admin/pesanan"
JALUR_PENEMPATAN = "/admin/kelas/penempatan-murid"
JALUR_PESAN_WA = "/admin/kelas/pesan-wa"
JALUR_GURU = "/admin?section=guru"
JALUR_KETERSEDIAAN = "/admin/jadwal/kapasitas"  # tujuan grup Guru (mockup: ke "sedia")
AWALAN_JADWAL_GURU = "/admin/jadwal"  # peta kapasitas (izin) dan pengganti (tawaran)

# Lima kelompok tampilan, urutan sesuai mockup (mock/hari.js). Grup tanpa item tidak dirender.
GRUP = (
    ("bukti", "Bukti transfer", JALUR_PESANAN),
    ("penempatan", "Penempatan", JALUR_PENEMPATAN),
    ("pesan", "Pesan WhatsApp", JALUR_PESAN_WA),
    ("guru", "Guru", JALUR_KETERSEDIAAN),
    ("sistem", "Sistem", JALUR_SAKELAR),
)
LABEL_PRIORITAS = {"mendesak": "Mendesak", "penting": "Penting", "tinjau": "Ringan"}


@dataclass(frozen=True)
class Kartu:
    """Satu kartu angka. ``nilai`` None berarti sumber gagal dibaca (bukan nol)."""

    nilai: Optional[int] = None
    keterangan: str = ""
    rincian: str = ""
    tautan: str = ""
    label_tautan: str = ""
    uang: bool = False


@dataclass(frozen=True)
class RingkasHariIni:
    """Tiga kartu K6. Semua bawaan "belum terbaca" supaya pemanggil tanpa data tidak menampilkan nol palsu."""

    pemasukan: Kartu = Kartu()
    paket_aktif: Kartu = Kartu()
    paket_habis: Kartu = Kartu()


def subjudul(sekarang: float, total: int, *, galat: bool = False) -> str:
    """Kalimat kepala "Hari ini": tanggal WIB + jumlah item antrean (angka yang sama dengan lencana)."""
    harinya = L.hari_ini(datetime.fromtimestamp(sekarang, WIB))
    if galat:
        return harinya  # galat: hanya tanggal, sesuai mockup galatKartu
    if not total:
        return "%s · tidak ada yang menunggu" % harinya
    return "%s · %d hal menunggu keputusan" % (harinya, total)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


dalam_bulan_wib = pemasukan.dalam_bulan_wib  # bentuk lama K6, tetap tersedia untuk pengujian


def hitung_pemasukan(pasangan: Iterable[Tuple[Optional[int], Optional[str]]], sekarang: float) -> Tuple[int, int]:
    """(total Rupiah, jumlah pembayaran) lunas pada bulan WIB berjalan; nominal kosong dilewati."""
    total = jumlah = 0
    for nominal, waktu in pasangan:
        if type(nominal) is not int or not dalam_bulan_wib(waktu, sekarang):
            continue
        total += nominal
        jumlah += 1
    return total, jumlah


def _sisa_detik(berakhir, sekarang: float) -> Optional[float]:
    dt = pemasukan.waktu_utc(berakhir)
    return None if dt is None else dt.timestamp() - sekarang


def hitung_paket(daftar: Iterable[Tuple[str, Optional[str]]], sekarang: float) -> Tuple[int, int, int, int]:
    """(aktif, Private, Mini Class, habis ≤ 7 hari) dari pasangan (kode_paket, berakhir) per anak/paket.

    Satu baris = satu paket anak (MAX berakhir). Paket yang sudah lewat tidak dihitung aktif maupun
    "habis ≤ 7 hari": kartu kedua menghitung paket yang masih berjalan dan akan berakhir.
    """
    aktif = privat = mini = habis = 0
    for kode, berakhir in daftar:
        sisa = _sisa_detik(berakhir, sekarang)
        if sisa is None or sisa <= 0:
            continue
        aktif += 1
        if kode == katalog.KODE_PRIVATE:
            privat += 1
        elif kode == katalog.KODE_MINI:
            mini += 1
        if sisa <= BATAS_HARI_PAKET * DETIK_PER_HARI:
            habis += 1
    return aktif, privat, mini, habis


def keterangan_pemasukan(jumlah: int) -> str:
    """Keterangan kartu pemasukan: jumlah pembayaran lunas, atau kalimat kosong bila belum ada (mockup)."""
    return "%d pembayaran lunas" % jumlah if jumlah else COPY_PEMASUKAN_KOSONG


def rincian_paket(privat: int, mini: int, aktif: int) -> str:
    """Keterangan kartu paket aktif: rincian Private dan Mini Class, atau "—" bila tidak ada paket aktif (mockup)."""
    return "%d Private · %d Mini Class" % (privat, mini) if aktif else COPY_PAKET_KOSONG


def _baca_pemasukan(path_admin, sekarang: float):
    """(total, jumlah) lunas bulan WIB berjalan; None bila satu jenis tidak terbaca atau waktunya hilang."""
    hasil_lunas = pemasukan.baca_lunas(path_admin, sekarang)
    return None if hasil_lunas is None else hitung_pemasukan(hasil_lunas.pasangan, sekarang)


_SQL_PAKET = (
    "SELECT a.siswa_id AS siswa_id, o.paket AS paket, MAX(a.berakhir) AS berakhir "
    "FROM kelas_akses a JOIN kelas_order o ON o.id=a.order_id "
    "GROUP BY a.siswa_id, o.paket")


def _baca_paket(path_admin) -> Tuple[Tuple[str, str], ...]:
    """(kode paket, berakhir) per (anak, paket); kelas belum dipasang/galat baca diteruskan."""
    with kelas_store.buka(path_admin) as kon:
        baris = kon.execute(_SQL_PAKET).fetchall()
    return tuple((b["paket"], b["berakhir"]) for b in baris)


def baca(path_admin, sekarang: float) -> RingkasHariIni:
    """Baca tiga kartu K6; tiap sumber gagal hanya menggagalkan kartunya sendiri."""
    try:
        hasil_pemasukan = _baca_pemasukan(path_admin, sekarang)
    except menunggu.GALAT_BACA:
        hasil_pemasukan = None
    try:
        daftar_paket = _baca_paket(path_admin)
    except menunggu.GALAT_BACA:
        daftar_paket = None

    if hasil_pemasukan is None:
        kartu_pemasukan = Kartu()
    else:
        total, jumlah = hasil_pemasukan
        kartu_pemasukan = Kartu(total, keterangan_pemasukan(jumlah), uang=True)

    if daftar_paket is None:
        kartu_aktif = Kartu()
        kartu_habis = Kartu()
    else:
        aktif, privat, mini, habis = hitung_paket(daftar_paket, sekarang)
        kartu_aktif = Kartu(aktif, rincian_paket(privat, mini, aktif))
        kartu_habis = Kartu(habis, tautan=JALUR_ANAK, label_tautan="Lihat anak")
    return RingkasHariIni(kartu_pemasukan, kartu_aktif, kartu_habis)


# --- pengelompokan antrean (tanpa menambah/menghapus item) ------------------------------------


def grup_item(item) -> str:
    """Peta satu `ItemAntrean` ke kunci grup; hanya membaca judul/jalur yang sudah ada.

    Pemetaan: bukti transfer (termasuk pembayaran belum ada bukti), penempatan (paket belum ditempatkan, kursi,
    perpanjangan, akun keluarga/login anak, pengajuan jadwal Private), pesan WA (`/admin/kelas/pesan-wa`, dicek
    sebelum jalur `/admin/kelas` lain), guru (izin, pengganti, guru baru, laporan sesi tanpa jurnal, murid baru),
    dan sistem (operasi, cadangan, laporan Peta belum terbit).
    """
    jalur = item.jalur or ""
    judul = item.judul or ""
    if admin_antrean_murid_baru.PENANDA_JUDUL_MURID_BARU in judul:
        return "guru"  # jalurnya Pesan WA, grupnya Guru
    if "verifikasi?order=" in jalur or jalur.startswith("/admin/pesanan?status=belum_bayar"):
        return "bukti"
    if jalur.startswith(JALUR_PESAN_WA):
        return "pesan"
    if jalur == admin_antrean.JALUR_JURNAL and admin_antrean.PENANDA_JUDUL_JURNAL in judul:
        return "guru"
    if jalur.startswith(JALUR_GURU) or jalur.startswith(AWALAN_JADWAL_GURU):
        return "guru"
    if jalur.startswith("#login-perlu-perhatian") or jalur.startswith("/admin?section=keluarga") \
            or jalur.startswith("/admin?section=siswa"):
        return "penempatan"
    if jalur.startswith("/admin/kelas"):
        # `kelas_admin_pages.RUTE` dipakai penempatan, tunggakan paket, dan pengajuan Private (anak belum dapat jadwal).
        return "penempatan"
    return "sistem"


def kelompokkan(item: Sequence) -> Tuple[Tuple[str, str, str, Tuple], ...]:
    """(kunci, judul, jalur, butir) per grup yang berisi, urutan `GRUP`; isi tetap urutan antrean."""
    hasil = []
    for kunci, judul, jalur in GRUP:
        butir = tuple(i for i in item if grup_item(i) == kunci)
        if butir:
            hasil.append((kunci, judul, jalur, butir))
    return tuple(hasil)


# --- render ------------------------------------------------------------------------------------


def _label_prioritas(item) -> Tuple[str, str]:
    tingkat = item.tingkat if item.tingkat in LABEL_PRIORITAS else "tinjau"
    return tingkat, LABEL_PRIORITAS[tingkat]


BATAS_UMUR_JAM = 48  # di bawah ini umur bukti ditulis dalam jam ("26 jam"), seperti mockup
JAM_TELAT = 24


def _umur(item, telat: bool) -> str:
    """Umur butir: "lewat 24 jam" hanya untuk bukti transfer yang menunggu (mockup), selain itu hitungan hari saja."""
    umur = item.umur_hari
    if umur is None:
        return '<span class="admin-sr">Umur tidak tersedia</span>'
    jam = item.umur_jam
    if umur <= 0 and not jam:
        return '<span class="admin-umur">Hari ini</span>'
    if jam is not None and jam < BATAS_UMUR_JAM:
        if telat and jam >= JAM_TELAT:
            return '<span class="admin-umur admin-umur-telat">lewat 24 jam · %d jam</span>' % jam
        return '<span class="admin-umur">%d jam</span>' % jam
    if telat:
        return '<span class="admin-umur admin-umur-telat">lewat 24 jam · %d hari</span>' % umur
    return '<span class="admin-umur">%d hari</span>' % umur


def _kelas_cta(item, tingkat: str) -> str:
    """Keputusan admin di baris itu (Mendesak, atau item bertanda `utama`): teal penuh seperti mockup
    `btn utama`; lainnya bergaris."""
    return "admin-tombol" if tingkat == "mendesak" or getattr(item, "utama", False) else "admin-antrean-cta"


def _tombol_tandai(item, tandai_guru: Optional[Mapping[str, str]]) -> str:
    """Form "Sudah saya hubungi" bila butir punya kunci momen dan token tersedia; selain itu kosong."""
    if not item.kunci_tandai or not tandai_guru:
        return ""
    return tandai_guru.get(item.kunci_tandai, "")


def _baris(item, tandai_guru: Optional[Mapping[str, str]] = None) -> str:
    tingkat, label = _label_prioritas(item)
    return (
        '<li class="admin-antrean-item">'
        '<span class="admin-urgensi admin-urgensi-%s"><span aria-hidden="true">●</span> %s</span>'
        '<div class="admin-antrean-isi"><h3>%s</h3><p>%s</p></div>%s'
        '%s<a class="%s" href="%s">%s</a></li>'
        % (tingkat, _e(label), _e(item.judul), _e(item.deskripsi), _umur(item, grup_item(item) == "bukti"),
           _tombol_tandai(item, tandai_guru), _kelas_cta(item, tingkat), _e(item.jalur), _e(item.cta))
    )


def _kartu_grup(judul: str, jalur: str, butir: Tuple, tandai_guru: Optional[Mapping[str, str]] = None) -> str:
    tampil = butir[:MAKS_BARIS_GRUP]
    sisa = len(butir) - len(tampil)
    tautan = admin_pola.tombol_baris("Lihat semua %d" % len(butir), jalur) if sisa else ""
    return (
        '<section class="admin-kartu admin-prioritas" aria-label="%s">'
        '<header class="admin-prioritas-kepala"><h2>%s <span class="admin-prioritas-jumlah">(%d)</span></h2>%s</header>'
        '<ol class="admin-antrean">%s</ol>%s</section>'
        % (_e(judul), _e(judul), len(butir), tautan, "".join(_baris(i, tandai_guru) for i in tampil),
           ('<p class="admin-antrean-sisa">%d lainnya, terlama di atas. %s</p>'
            % (sisa, admin_pola.tombol_baris("Buka %s" % judul, jalur))) if sisa else "")
    )


def kartu_galat_antrean() -> str:
    """Kartu galat antrean; lencana menu disembunyikan pemanggil dengan `SinyalNav()` kosong."""
    return admin_pola.galat_kartu(
        "Antrean tidak bisa dimuat",
        "Basis data pembayaran sedang sibuk. Angka di menu disembunyikan sampai data terbaca lagi, "
        "supaya tidak tampil nol yang keliru.",
        alamat_ulang="/admin",
    )


def _kartu_angka(judul: str, kartu: Kartu) -> str:
    if kartu.nilai is None:
        isi = '<div><strong>—</strong><span>%s</span></div>' % _e(KARTU_GAGAL)
        tautan = ""
    else:
        angka = rupiah(kartu.nilai) if kartu.uang else str(kartu.nilai)
        keterangan = ('<span>%s</span>' % _e(kartu.keterangan)) if kartu.keterangan else ""
        rincian = ('<span>%s</span>' % _e(kartu.rincian)) if kartu.rincian else ""
        tautan = (admin_pola.tombol_baris(kartu.label_tautan, kartu.tautan)
                  if kartu.tautan and kartu.label_tautan else "")
        isi = '<div><strong>%s</strong>%s%s</div>' % (_e(angka), keterangan, rincian)
    return ('<article class="admin-kartu admin-stat"><h2>%s</h2>%s%s</article>'
            % (_e(judul), isi, tautan))


def _chip_layanan(status_layanan) -> str:
    bagian = []
    for _label, nilai in (status_layanan or {}).items():
        teks, nada = nilai if isinstance(nilai, tuple) else (nilai, "netral")
        bagian.append(admin_pola.chip(str(teks), nada))
    return "".join(bagian)


def render(ringkas: RingkasHariIni, *, antrean=None, status_layanan=None, galat_antrean: bool = False,
           tandai_guru: Optional[Mapping[str, str]] = None) -> str:
    """HTML papan Hari ini: tiga kartu angka, antrean per grup, lalu baris kondisi layanan."""
    angka = RingkasHariIni() if galat_antrean else ringkas  # mockup: selama antrean galat angka "—", bukan nilai lama
    kartu = (
        '<section class="admin-hari-angka" aria-label="Angka hari ini">'
        + _kartu_angka("Pemasukan bulan ini", angka.pemasukan)
        + _kartu_angka("Paket aktif", angka.paket_aktif)
        + _kartu_angka("Paket habis ≤ 7 hari", angka.paket_habis)
        + '</section>'
    )
    if galat_antrean:
        antrean_html = kartu_galat_antrean()
    else:
        butir = () if antrean is None else tuple(antrean.semua)  # seluruh butir: "Lihat semua N" tidak terpotong
        grup = kelompokkan(butir)
        if not grup:
            antrean_html = admin_pola.kosong(
                "Antrean beres",
                "Tidak ada bukti, penempatan, atau pesan yang menunggu. Angka di menu ikut nol.",
            )
        else:
            antrean_html = "".join(_kartu_grup(judul, jalur, isi, tandai_guru) for _kunci, judul, jalur, isi in grup)
    layanan = (
        '<section class="admin-kartu admin-status-baris" aria-label="Kondisi layanan">'
        '<h2>Kondisi layanan</h2>%s%s</section>'
        % (_chip_layanan(status_layanan), admin_pola.tombol_baris("Sakelar fitur", JALUR_SAKELAR))
    )
    return '<div class="admin-hari-ini admin-ringkasan">%s%s%s</div>' % (kartu, antrean_html, layanan)
