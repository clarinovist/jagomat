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
from datetime import datetime, timedelta, timezone
import html
from typing import Iterable, Optional, Sequence, Tuple

import admin_antrean
import admin_labels as L
import admin_pola
import admin_pembayaran_semua as bayar
import admin_transfer_menunggu as menunggu
import database
import kelas_store
import paket_belajar_katalog as katalog
import pesanan
from pesanan_transfer_pages import rupiah

WIB = timezone(timedelta(hours=7))
UTC = timezone.utc
BATAS_HARI_PAKET = 7
DETIK_PER_HARI = 86_400
BATAS_PEMASUKAN = 1_000  # batas aman per jenis; jauh di atas volume bulanan wajar
MAKS_BARIS_GRUP = 4
KARTU_GAGAL = "belum terbaca"
JALUR_ANAK = "/admin?section=siswa"
JALUR_SAKELAR = "/admin/sakelar"
JALUR_PESANAN = "/admin/pesanan"
JALUR_PENEMPATAN = "/admin/kelas/penempatan-murid"
JALUR_PESAN_WA = "/admin/kelas/pesan-wa"
JALUR_PRIVATE = "/admin/kelas/private"
JALUR_GURU = "/admin?section=guru"
AWALAN_JADWAL_GURU = "/admin/jadwal"  # peta kapasitas (izin) dan pengganti (tawaran)

# Enam kelompok tampilan. Urutannya urutan kartu di halaman; grup tanpa item tidak dirender.
GRUP = (
    ("bukti", "Bukti transfer", JALUR_PESANAN),
    ("penempatan", "Penempatan & anak", JALUR_PENEMPATAN),
    ("pesan", "Pesan WhatsApp", JALUR_PESAN_WA),
    ("jadwal", "Jadwal Private", JALUR_PRIVATE),
    ("guru", "Guru", JALUR_GURU),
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
        return "%s · antrean belum terbaca" % harinya
    if not total:
        return "%s · tidak ada yang menunggu" % harinya
    return "%s · %d hal menunggu keputusan" % (harinya, total)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _waktu_utc(nilai) -> Optional[datetime]:
    """Waktu ledger UTC naif (atau ISO berzona) sebagai datetime UTC; None bila tidak sah."""
    if not nilai:
        return None
    try:
        dt = datetime.fromisoformat(str(nilai).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def dalam_bulan_wib(waktu, sekarang: float) -> bool:
    """True bila waktu ledger jatuh pada bulan kalender WIB yang memuat epoch ``sekarang``.

    Waktu ledger disimpan UTC naif; tanggal 1 pukul 00.30 WIB masih tanggal terakhir bulan lalu di UTC
    dan harus ikut bulan berjalan.
    """
    dt = _waktu_utc(waktu)
    if dt is None:
        return False
    lokal = dt.astimezone(WIB)
    kini = datetime.fromtimestamp(sekarang, WIB)
    return (lokal.year, lokal.month) == (kini.year, kini.month)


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
    dt = _waktu_utc(berakhir)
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


def _markah(jumlah: int) -> str:
    return ",".join("?" * jumlah)


_SQL_WAKTU_PETA = (
    "SELECT o.order_id AS order_id,"
    "COALESCE((SELECT r.dibuat FROM pesanan_receipt r WHERE r.order_id=o.order_id AND r.hasil='lunas'),"
    "(SELECT t.dibuat FROM transfer_lunas t WHERE t.order_id=o.order_id)) AS waktu "
    "FROM pesanan_order o WHERE o.order_id IN (%s)")


def _waktu_lunas(path_admin, baris: Sequence[bayar.BarisBayar]) -> dict:
    """{order_id: waktu lunas} dari sumber terdekat tiap jenis; galat baca diteruskan."""
    peta = tuple(b.order_id for b in baris if b.jenis == bayar.JENIS_PETA)
    harian = tuple(b.order_id for b in baris if b.jenis == bayar.JENIS_HARIAN)
    kelas = tuple(b.order_id for b in baris if b.jenis == bayar.JENIS_KELAS)
    hasil = {}
    if peta:
        with pesanan.buka(path_admin) as kon:
            hasil.update((b["order_id"], b["waktu"]) for b in kon.execute(_SQL_WAKTU_PETA % _markah(len(peta)), peta))
    if harian:
        with database.buka() as kon:
            hasil.update((b["order_id"], b["dibuat"]) for b in kon.execute(
                "SELECT order_id,dibuat FROM harian_akses WHERE order_id IN (%s)" % _markah(len(harian)), harian))
    if kelas:
        with kelas_store.buka(path_admin) as kon:
            hasil.update((b["order_id"], b["dibuat"]) for b in kon.execute(
                "SELECT order_id,dibuat FROM kelas_akses WHERE order_id IN (%s)" % _markah(len(kelas)), kelas))
    return hasil


def _baca_pemasukan(path_admin, sekarang: float):
    """(total, jumlah) lunas bulan WIB berjalan; None bila satu jenis tidak terbaca atau waktunya hilang."""
    iso = datetime.fromtimestamp(sekarang, UTC).strftime("%Y-%m-%dT%H:%M:%S")
    baris, gagal = bayar.baca(path_admin, iso, batas=BATAS_PEMASUKAN)
    if gagal:
        return None
    lunas = tuple(b for b in baris if b.status == bayar.S_LUNAS)
    if not lunas:
        return 0, 0
    waktu = _waktu_lunas(path_admin, lunas)
    pasangan = []
    for item in lunas:
        waktu_item = waktu.get(item.order_id)
        if item.nominal is None or waktu_item is None:
            return None
        pasangan.append((item.nominal, waktu_item))
    return hitung_pemasukan(pasangan, sekarang)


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
        pemasukan = _baca_pemasukan(path_admin, sekarang)
    except menunggu.GALAT_BACA:
        pemasukan = None
    try:
        daftar_paket = _baca_paket(path_admin)
    except menunggu.GALAT_BACA:
        daftar_paket = None

    if pemasukan is None:
        kartu_pemasukan = Kartu()
    else:
        total, jumlah = pemasukan
        kartu_pemasukan = Kartu(total, "%d pembayaran lunas" % jumlah, uang=True)

    if daftar_paket is None:
        kartu_aktif = Kartu()
        kartu_habis = Kartu()
    else:
        aktif, privat, mini, habis = hitung_paket(daftar_paket, sekarang)
        kartu_aktif = Kartu(aktif, "%d Private · %d Mini Class" % (privat, mini))
        kartu_habis = Kartu(habis, tautan=JALUR_ANAK, label_tautan="Lihat anak")
    return RingkasHariIni(kartu_pemasukan, kartu_aktif, kartu_habis)


# --- pengelompokan antrean (tanpa menambah/menghapus item) ------------------------------------


def grup_item(item) -> str:
    """Peta satu `ItemAntrean` ke kunci grup; hanya membaca judul/jalur yang sudah ada.

    Pemetaan: bukti transfer (termasuk pembayaran belum ada bukti), penempatan & anak (paket belum ditempatkan,
    kursi, perpanjangan, akun keluarga/login anak), pesan WA (`/admin/kelas/pesan-wa`, dicek sebelum jalur
    `/admin/kelas` lain), jadwal Private, guru (izin, pengganti, guru baru, laporan sesi tanpa jurnal), dan
    sistem (operasi, cadangan, laporan Peta belum terbit).
    """
    jalur = item.jalur or ""
    judul = item.judul or ""
    if "verifikasi?order=" in jalur or jalur.startswith("/admin/pesanan?status=belum_bayar"):
        return "bukti"
    if jalur.startswith(JALUR_PESAN_WA):
        return "pesan"
    if jalur.startswith("/admin/kelas/private"):
        return "jadwal"
    if jalur == admin_antrean.JALUR_JURNAL and admin_antrean.PENANDA_JUDUL_JURNAL in judul:
        return "guru"
    if jalur.startswith(JALUR_GURU) or jalur.startswith(AWALAN_JADWAL_GURU):
        return "guru"
    if jalur.startswith("#login-perlu-perhatian") or jalur.startswith("/admin?section=keluarga") \
            or jalur.startswith("/admin?section=siswa"):
        return "penempatan"
    if jalur.startswith("/admin/kelas"):
        # `kelas_admin_pages.RUTE` dipakai penempatan dan tunggakan paket; judul membedakannya.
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


def _umur(item) -> str:
    umur = item.umur_hari
    if umur is None:
        return '<span class="admin-sr">Umur tidak tersedia</span>'
    if umur <= 0:
        return '<span class="admin-umur">Hari ini</span>'
    return ('<span class="admin-umur admin-umur-telat">lewat 24 jam · %d hari</span>' % umur)


def _baris(item) -> str:
    tingkat, label = _label_prioritas(item)
    return (
        '<li class="admin-antrean-item">'
        '<span class="admin-urgensi admin-urgensi-%s"><span aria-hidden="true">●</span> %s</span>'
        '<div class="admin-antrean-isi"><h3>%s</h3><p>%s</p></div>%s'
        '<a class="admin-antrean-cta" href="%s">%s</a></li>'
        % (tingkat, _e(label), _e(item.judul), _e(item.deskripsi), _umur(item), _e(item.jalur), _e(item.cta))
    )


def _kartu_grup(judul: str, jalur: str, butir: Tuple) -> str:
    tampil = butir[:MAKS_BARIS_GRUP]
    sisa = len(butir) - len(tampil)
    tautan = ('<a class="admin-tautan" href="%s">Lihat semua %d</a>' % (_e(jalur), len(butir))) if sisa else ""
    return (
        '<section class="admin-kartu admin-prioritas" aria-label="%s">'
        '<header class="admin-prioritas-kepala"><h2>%s (%d)</h2>%s</header>'
        '<ol class="admin-antrean">%s</ol>%s</section>'
        % (_e(judul), _e(judul), len(butir), tautan, "".join(_baris(i) for i in tampil),
           ('<p class="admin-antrean-sisa">%d lainnya, terlama di atas.</p>' % sisa) if sisa else "")
    )


def kartu_galat_antrean() -> str:
    """Kartu galat antrean; lencana menu disembunyikan pemanggil dengan `SinyalNav()` kosong."""
    return (
        '<section class="admin-kartu admin-galat" role="alert">'
        '<h2>Antrean tidak bisa dimuat</h2>'
        '<p>Sumber antrean sedang sibuk atau belum siap. Angka di menu disembunyikan sampai data terbaca lagi.</p>'
        '<p><a class="admin-tombol admin-tombol-sekunder" href="/admin">Coba lagi</a></p></section>'
    )


def _kartu_angka(judul: str, kartu: Kartu) -> str:
    if kartu.nilai is None:
        isi = '<div><strong>—</strong><span>%s</span></div>' % _e(KARTU_GAGAL)
        tautan = ""
    else:
        angka = rupiah(kartu.nilai) if kartu.uang else str(kartu.nilai)
        keterangan = ('<span>%s</span>' % _e(kartu.keterangan)) if kartu.keterangan else ""
        rincian = ('<span>%s</span>' % _e(kartu.rincian)) if kartu.rincian else ""
        tautan = ('<a class="admin-tautan" href="%s">%s</a>' % (_e(kartu.tautan), _e(kartu.label_tautan))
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


def render(ringkas: RingkasHariIni, *, antrean=None, status_layanan=None, galat_antrean: bool = False) -> str:
    """HTML papan Hari ini: tiga kartu angka, antrean per grup, lalu baris kondisi layanan."""
    kartu = (
        '<section class="admin-hari-angka" aria-label="Angka hari ini">'
        + _kartu_angka("Pemasukan bulan ini", ringkas.pemasukan)
        + _kartu_angka("Paket aktif", ringkas.paket_aktif)
        + _kartu_angka("Paket habis ≤ 7 hari", ringkas.paket_habis)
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
            antrean_html = "".join(_kartu_grup(judul, jalur, isi) for _kunci, judul, jalur, isi in grup)
    layanan = (
        '<section class="admin-kartu admin-status-baris" aria-label="Kondisi layanan">'
        '<h2>Kondisi layanan</h2>%s'
        '<a class="admin-tombol admin-tombol-sekunder" href="%s">Sakelar fitur</a></section>'
        % (_chip_layanan(status_layanan), _e(JALUR_SAKELAR))
    )
    return '<div class="admin-hari-ini admin-ringkasan">%s%s%s</div>' % (kartu, antrean_html, layanan)
