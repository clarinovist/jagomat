"""Rincian nominal tagihan kelas untuk satu pembeli: deposit Peta aktif (SELECT saja).

Nominal HANYA dihitung di server dari katalog (`paket_belajar_katalog.hitung_rincian`) dan deposit yang dibaca di
sini; tidak ada angka dari form. Potongan deposit = nominal bayar order Peta (`pesanan_order.rupiah`) yang dipotong,
bukan nominal transfer; bila nominal itu tidak sama dengan nilai yang diizinkan CHECK tagihan, tagihan gagal tertutup.

Deposit aktif = order Peta MILIK akun pembeli untuk anak ini (`pesanan_order` UNIQUE per anak; `akun_id` wajib sama)
yang keadaan purna-nya `aktif` (lunas, tidak direfund, tidak ditahan, belum dipakai, belum 90 hari). Purna belum
terpasang = tidak ada deposit. Sejak tagihan dibuat, ia MEMEGANG deposit itu (keputusan 24 Des 2026): untuk disetujui
atau dilanjutkan 24 jam, 90 hari dinilai saat order pertama di rantainya dibuat; syarat lain tetap dinilai saat ini.
Tagihan baru dan pemulihan tagihan batal tetap menuntut deposit aktif saat ini. Deposit yang sudah dipegang tagihan
LAIN anak ini yang masih terbuka tidak dipotongkan dua kali (pemakaian ledger tetap sekali, dicatat saat lunas).

Diskon anak kedua sudah dihapus (25 Nov 2026): tidak ada lagi penanda keluarga yang memengaruhi harga.
"""
from __future__ import annotations

from typing import Optional, Tuple

import harga
import kelas_dasar as k
import kelas_status as ks
import paket_belajar_katalog as katalog
import pembayaran_lanjutan as pl
import purna
import schema_kelas as sk


def _peta_milik(kon, akun_id: str, siswa_id: int) -> Optional[str]:
    baris = kon.execute("SELECT order_id FROM pesanan_order WHERE siswa_id=? AND akun_id=?",
                        (siswa_id, akun_id)).fetchone()
    return None if baris is None else baris["order_id"]


def deposit_aktif(kon, akun_id: str, siswa_id: int, kini: str) -> Optional[str]:
    """order_id Peta yang deposit-nya aktif untuk akun dan anak ini pada `kini`, atau None."""
    if not purna.terpasang(kon):
        return None
    order_id = _peta_milik(kon, akun_id, siswa_id)
    if order_id is None:
        return None
    return order_id if purna.keadaan(kon, order_id, kini).voucher == purna.VOUCHER_AKTIF else None


def _deposit_dipegang_lain(kon, akun_id: str, siswa_id: int, kode_paket: str, deposit_order: str, kini: str,
                           abaikan_order: Optional[str] = None) -> bool:
    for order, _, _ in ks.order_terbuka_siswa(kon, akun_id, siswa_id, kini):
        if order["paket"] == kode_paket or order["id"] == abaikan_order:
            continue
        if ks.baris_tagihan(kon, order["id"])["deposit_order_id"] == deposit_order:
            return True
    return False


def deposit_masih_tersedia(kon, akun_id: str, siswa_id: int, kode_paket: str, deposit_order: str, kini: str) -> bool:
    """True bila `deposit_order` masih deposit aktif anak ini DAN tidak dipegang tagihan terbuka paket lain.

    Dipakai saat tagihan batal yang berdeposit dipulihkan: deposit yang sudah dipakai (lunas) atau dipegang tagihan lain
    tidak boleh dipotongkan lagi.
    """
    aktif = deposit_aktif(kon, akun_id, siswa_id, kini) == deposit_order
    return aktif and not _deposit_dipegang_lain(kon, akun_id, siswa_id, kode_paket, deposit_order, kini)


def waktu_pegang_deposit(kon, order_id: str) -> str:
    """Saat tagihan kelas ini mulai memegang deposit: `dibuat` order pertama di rantai lanjutannya."""
    return ks.baris_order(kon, pl.order_awal(kon, pl.LEDGER_KELAS, order_id))["dibuat"]


def deposit_bisa_dilanjutkan(kon, order, deposit_order: str, kini: str) -> bool:
    """Untuk lanjutan 24 jam `order`: deposit yang ia pegang masih sah dan tidak dipegang tagihan paket lain."""
    akun_id, siswa_id = order["akun_id"], order["siswa_id"]
    if not purna.terpasang(kon) or _peta_milik(kon, akun_id, siswa_id) != deposit_order:
        return False
    pegang = waktu_pegang_deposit(kon, order["id"])
    voucher = purna.keadaan(kon, deposit_order, kini, waktu_pegang=pegang).voucher
    return voucher == purna.VOUCHER_AKTIF and not _deposit_dipegang_lain(
        kon, akun_id, siswa_id, order["paket"], deposit_order, kini)


def _kelas_terpasang(kon) -> bool:
    ada = {b[0] for b in kon.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return ada.issuperset(sk.TABEL_LEDGER)


def deposit_dipotongkan_terbuka(kon, deposit_order: str, sekarang) -> bool:
    """True bila `deposit_order` sedang dipotongkan di tagihan kelas yang masih terbuka (peringatan refund admin)."""
    if not _kelas_terpasang(kon):
        return False
    kini = k.ke_baku(sekarang)
    orders = kon.execute("SELECT %s FROM kelas_order WHERE id IN (SELECT order_id FROM kelas_tagihan "
                         "WHERE deposit_order_id=?)" % ks.KOLOM_ORDER, (deposit_order,)).fetchall()
    return any(ks.status_dari(o, ks.fakta_order(kon, o["id"]), kini) in k.STATUS_TERBUKA for o in orders)


def nominal_deposit(kon, order_id: str) -> int:
    """Nominal bayar order Peta (`pesanan_order.rupiah`) yang dipotongkan ke tagihan; fail-closed bila tidak sesuai.

    Nilai yang diizinkan = `katalog.RUPIAH_DEPOSIT`, sama dengan CHECK `kelas_tagihan.potongan_deposit IN (0, ...)` di
    `schema_kelas` (DDL TIDAK diubah). Mengubah harga Peta kelak butuh rebuild tabel `kelas_tagihan` (Kritis, sidik
    kontrak). Mengubah konstanta saja membuat tagihan baru gagal dengan `DepositTidakSah`, bukan potongan diam-diam.
    """
    baris = kon.execute("SELECT rupiah FROM pesanan_order WHERE order_id=?", (order_id,)).fetchone()
    nominal = None if baris is None else baris["rupiah"]
    if type(nominal) is not int or nominal != katalog.RUPIAH_DEPOSIT:
        raise k.DepositTidakSah("nominal deposit Peta tidak sesuai nilai tagihan")
    return nominal


def rincian_untuk(kon, akun_id: str, siswa_id: int, kode_paket: str, kini: str,
                  abaikan_order: Optional[str] = None) -> Tuple[katalog.Rincian, Optional[str]]:
    """(rincian, order_id Peta yang dipotongkan atau None) untuk tagihan BARU paket ini pada `kini`.

    `abaikan_order`: tagihan yang sedang digantikan; deposit yang ia pegang tidak dianggap dipegang lain.
    Harga bulanan dibaca dari harga aktif admin (`harga.harga_aktif`, koneksi yang sama). Galat skema harga
    dibiarkan naik: tagihan baru gagal tertutup, tidak memakai harga katalog diam-diam.
    """
    deposit = deposit_aktif(kon, akun_id, siswa_id, kini)
    if deposit is not None and _deposit_dipegang_lain(
            kon, akun_id, siswa_id, kode_paket, deposit, kini, abaikan_order):
        deposit = None
    harga_paket = harga.harga_aktif(kon, kode_paket)
    potongan = 0 if deposit is None else nominal_deposit(kon, deposit)
    rincian = katalog.hitung_rincian(kode_paket, potongan_deposit=potongan, harga_paket=harga_paket)
    return rincian, (deposit if rincian.potongan_deposit > 0 else None)
