"""Pembaca baca-saja satu tagihan untuk halaman Detail tagihan (F2, pola layar 48) dari empat jenis pembayaran.

Halaman daftar Kotak masuk (`admin_pembayaran_semua`) sudah menyatukan ketiga ledger; modul ini melengkapi satu barisnya
menjadi kerangka yang sama untuk semua jenis: ringkasan, daftar bukti, dan garis waktu "Perjalanan".

Sumbernya pembaca yang SUDAH ada, tanpa kueri tulis dan tanpa salinan aturan status:

* Peta Kemampuan — `pesanan_admin_transfer.detail` (+ `pesanan_status.jendela_terbaru` untuk batas bayar).
* Latihan Harian — `harian_langganan_putusan.detail`.
* Paket Belajar — `kelas_putusan.detail`.
* Paket Lomba — `lomba_paket_putusan.detail`.

Jenis ditentukan dari awalan kode order (`ord_`, `hor_`, `kor_`, `lor_`); kode yang tidak sah atau tidak ditemukan = `None`.
Nama anak diisi pemanggil lewat `admin_pembayaran_semua.nama_anak` (modul ini tidak membaca kontak, akun, nama berkas,
atau sha256). Waktu tetap UTC naif seperti ledger; renderer menampilkannya dalam WIB.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence, Tuple

import admin_pembayaran_semua as semua
import database
import harian_langganan_dasar as hd
import harian_langganan_putusan as harian_putusan
import harian_refund
import kelas_dasar as kd
import kelas_putusan
import kelas_store
import lomba_paket_dasar as ld
import lomba_paket_putusan
import pembayaran_lanjutan as pl
import pengembalian_kelas
import pesanan
import pesanan_admin_order
import pesanan_admin_transfer as pat
import pesanan_dasar as d
from admin_tagihan_pages import LABEL_MIME
from pesanan_transfer_pages import rupiah

AWALAN = ((d.PREFIX_ORDER, semua.JENIS_PETA), (hd.PREFIX_ORDER, semua.JENIS_HARIAN), (kd.PREFIX_ORDER, semua.JENIS_KELAS),
          (ld.PREFIX_ORDER, semua.JENIS_LOMBA))
JALUR_BUKTI = {
    semua.JENIS_PETA: "/admin/pesanan/bukti",
    semua.JENIS_HARIAN: "/admin/langganan/bukti",
    semua.JENIS_KELAS: "/admin/kelas/bukti",
    semua.JENIS_LOMBA: "/admin/bukti-lomba/bukti",
}
LABEL_JUDUL = "Tagihan dibuat"
LABEL_BUKTI = "Bukti %d diunggah"
LABEL_SETUJU = "Disetujui admin"
LABEL_TOLAK = "Bukti %d ditolak"
LABEL_TOLAK_TANPA_NOMOR = "Bukti ditolak"
LABEL_KEDALUWARSA = "Kedaluwarsa"
LABEL_REFUND = "Pengembalian dana dicatat"
LABEL_MENUNGGU_KEPUTUSAN = "Menunggu keputusan admin"
LABEL_MENUNGGU_BAYAR = "Menunggu pembayaran"
KETERANGAN_DIBUAT = "batas bayar %d jam"
KETERANGAN_SETUJU = "paket aktif"
KETERANGAN_KEDALUWARSA = "lewat %d jam tanpa bukti"
KETERANGAN_KEDALUWARSA_DITOLAK = "lewat %d jam, bukti ditolak"  # bukti yang menunggu tidak pernah kedaluwarsa
KETERANGAN_MENUNGGU_BAYAR = "batas bayar"
NADA_MERAH = "merah"
NADA_ABU = "abu"
# (jam bayar saat tagihan dibuat, jam bayar tenggat yang berlaku sekarang)
JAM_BAWAAN = (d.KEDALUWARSA_JAM, d.KEDALUWARSA_JAM)


def jenis_dari_kode(kode) -> Optional[str]:
    """Jenis pembayaran dari awalan kode order; None bila kode bukan milik keempat ledger ini."""
    if type(kode) is not str:
        return None
    for awalan, jenis in AWALAN:
        if kode.startswith(awalan):
            return jenis
    return None


_PERIKSA_KODE = {semua.JENIS_PETA: d.periksa_order_id,
                 semua.JENIS_HARIAN: hd.periksa_order_id,
                 semua.JENIS_KELAS: kd.periksa_order_id,
                 semua.JENIS_LOMBA: ld.periksa_order_id}


def periksa_kode(nilai) -> str:
    """Kode order salah = `PesananDataTidakSah` (pemanggil menanggapinya sebagai 404, seperti rute lain).

    Bentuk kode divalidasi aturan domain jenisnya (`ord_`/`hor_`/`kor_` + 32 hex), bukan hanya awalannya, supaya kode
    cacat tidak lolos sampai kueri dan berakhir sebagai 503.
    """
    jenis = jenis_dari_kode(nilai)
    if jenis is None:
        raise d.PesananDataTidakSah("kode tagihan tidak sah")
    return _PERIKSA_KODE[jenis](nilai)


KEADAAN_DISETUJUI = "disetujui"
KEADAAN_DITOLAK = "ditolak"


def _dengan_putusan(bukti: Mapping, putusan: Mapping) -> dict:
    setuju = putusan.get("keputusan") == "setuju"
    return {**bukti, "keadaan": KEADAAN_DISETUJUI if setuju else KEADAAN_DITOLAK,
            "alasan": "" if setuju else (putusan.get("alasan") or ""), "berputusan": True}


def _pasangkan_putusan(daftar: Sequence[Mapping], keputusan: Sequence[Mapping]) -> list:
    """Bukti yang sudah diputuskan diberi Disetujui atau Ditolak dari riwayat putusan, terlama dulu.

    Satu putusan per bukti (halaman verifikasi memutuskan satu bukti pada satu waktu). Jumlah keduanya tidak cocok =
    tidak ada yang ditebak: bukti tetap "diputuskan" (netral).
    """
    diputuskan = [b for b in daftar if b.get("keadaan") == "diputuskan"]
    if len(diputuskan) != len(keputusan):
        return list(daftar)
    per_id = {b.get("id"): k for b, k in zip(diputuskan, keputusan)}
    return [_dengan_putusan(b, per_id[b.get("id")]) if b.get("id") in per_id else b for b in daftar]


def _bukti(daftar, jenis: str, kode: str, keputusan) -> tuple:
    """Daftar bukti untuk renderer: nomor, waktu, jenis berkas, ukuran, keadaan (termasuk Disetujui/Ditolak), dan tautan.

    Tautan "Buka" menuju halaman verifikasi jenis itu (`jalur_verifikasi`) untuk bukti yang masih menunggu, dan
    berkas bukti untuk yang sudah diputuskan. Tanpa nama berkas dan tanpa sha256.
    """
    alamat = JALUR_BUKTI[jenis]
    return tuple({"nomor": nomor, "waktu": b.get("diunggah") or b.get("waktu"),
                  "mime": b.get("mime") or "", "ukuran": b.get("ukuran"),
                  "keadaan": b.get("keadaan") or "menunggu", "alasan": b.get("alasan") or "",
                  "berputusan": bool(b.get("berputusan")), "jalur": "%s?id=%s" % (alamat, b.get("id")),
                  "jalur_verifikasi": semua.jalur_verifikasi(jenis, kode)}
                 for nomor, b in enumerate(_pasangkan_putusan(list(daftar or ()), list(keputusan or ())), 1))


def _baris(judul: str, waktu, keterangan: str = "", nada: str = "") -> dict:
    return {"judul": judul, "keterangan": keterangan, "waktu": waktu, "nada": nada}


def _kunci_urut(baris: dict) -> tuple:
    """Langkah tanpa waktu di ujung garis waktu (kosong lebih kecil dari tanggal apa pun, jadi dibalik dulu)."""
    return (not baris["waktu"], baris["waktu"] or "")


def _menunggu(status: str, kedaluwarsa) -> Optional[dict]:
    """Langkah abu yang sedang ditunggu (mockup): keputusan admin, atau pembayaran sampai batas bayar."""
    if status == semua.S_MENUNGGU:
        return _baris(LABEL_MENUNGGU_KEPUTUSAN, None, nada=NADA_ABU)
    if status == semua.S_BELUM_BAYAR:
        return _baris(LABEL_MENUNGGU_BAYAR, kedaluwarsa, KETERANGAN_MENUNGGU_BAYAR, NADA_ABU)
    return None


def _keterangan_dibuat(nominal, jam: int) -> str:
    """"Rp… · batas bayar 72 jam" (mockup); nominal belum tercatat = hanya batas bayar."""
    batas = KETERANGAN_DIBUAT % jam
    return "%s · %s" % (rupiah(nominal), batas) if nominal else batas


def _jam_order(kon, ledger: str, kode: str) -> int:
    """Jam bayar satu order: order lanjutan sesudah penolakan hanya `JAM_LANJUTAN`."""
    return d.KEDALUWARSA_JAM if pl.alasan_warisan(kon, ledger, kode) is None else pl.JAM_LANJUTAN


def _langkah_satu_putusan(keputusan: Mapping, nomor: Optional[int]) -> dict:
    if keputusan.get("keputusan") == "setuju":
        return _baris(LABEL_SETUJU, keputusan.get("dibuat"), KETERANGAN_SETUJU)
    judul = LABEL_TOLAK % nomor if nomor else LABEL_TOLAK_TANPA_NOMOR
    return _baris(judul, keputusan.get("dibuat"), keputusan.get("alasan") or "", NADA_MERAH)


def _langkah_putusan(bukti: Sequence[Mapping], keputusan: Sequence[Mapping]) -> list:
    """Langkah Disetujui dan Bukti N ditolak; nomor bukti hanya bila jumlah bukti berputusan sama dengan riwayat putusan."""
    berputusan = [b["nomor"] for b in bukti if b.get("berputusan")]
    bernomor = berputusan if len(berputusan) == len(keputusan or ()) else [None] * len(keputusan or ())
    return [_langkah_satu_putusan(k, nomor) for k, nomor in zip(keputusan or (), bernomor)]


def _langkah(dibuat, bukti, keputusan, kedaluwarsa, status: str, refund: bool = False, nominal=None,
             jam: Tuple[int, int] = JAM_BAWAAN) -> tuple:
    """Garis waktu "Perjalanan": hanya langkah yang datanya ada, terurut waktu; langkah tanpa waktu di ujung."""
    langkah = [_baris(LABEL_JUDUL, dibuat, _keterangan_dibuat(nominal, jam[0]))]
    langkah.extend(_baris(LABEL_BUKTI % b["nomor"], b["waktu"], LABEL_MIME.get(b.get("mime") or "", "")) for b in bukti)
    langkah.extend(_langkah_putusan(bukti, keputusan or ()))
    if refund:
        langkah.append(_baris(LABEL_REFUND, None, nada=NADA_MERAH))
    if status == semua.S_KEDALUWARSA:
        keterangan = KETERANGAN_KEDALUWARSA_DITOLAK if bukti else KETERANGAN_KEDALUWARSA
        langkah.append(_baris(LABEL_KEDALUWARSA, kedaluwarsa, keterangan % jam[1], NADA_MERAH))
    menunggu = _menunggu(status, kedaluwarsa)
    if menunggu is not None:
        langkah.append(menunggu)
    return tuple(sorted(langkah, key=_kunci_urut))


def _peta(path_admin, kode: str, sekarang_iso: str) -> Optional[dict]:
    """Peta Kemampuan: `pesanan_admin_order.detail_order` (tanpa perlu transfer terpasang) + daftar bukti transfer."""
    with pesanan.buka(path_admin) as kon:
        detail = pesanan_admin_order.detail_order(kon, kode, sekarang_iso)
        if detail is None:
            return None
        transfer = pat.detail(kon, kode, sekarang_iso) or {}
        jam_akhir = pl.JAM_LANJUTAN if pl.jendela_peta_lanjutan(kon, kode) else d.KEDALUWARSA_JAM
        baris = kon.execute("SELECT siswa_id FROM pesanan_order WHERE order_id=?", (kode,)).fetchone()
    status = semua.status_seragam(semua.JENIS_PETA, detail["status"])
    bukti = _bukti(transfer.get("bukti"), semua.JENIS_PETA, kode, transfer.get("keputusan"))
    keputusan = transfer.get("keputusan") or ()
    return {"jenis": semua.JENIS_PETA, "order_id": kode, "siswa_id": baris["siswa_id"] if baris else None,
            "akun": detail["akun"], "produk": semua.label_jenis(semua.JENIS_PETA), "paket": "",
            "nominal": detail["nominal"], "status": status, "status_mentah": detail["status"],
            "dibuat": detail["dibuat"], "kedaluwarsa": detail["kedaluwarsa"], "bukti": bukti,
            "keputusan": keputusan, "purna": detail["purna"],
            "langkah": _langkah(detail["dibuat"], bukti, keputusan, detail["kedaluwarsa"], status,
                                refund=detail["status"] == d.STATUS_DIREFUND, nominal=detail["nominal"],
                                jam=(d.KEDALUWARSA_JAM, jam_akhir)),
            "jam_bayar": jam_akhir, "bisa_refund": detail["status"] in d.STATUS_BISA_REFUND}


def _harian(kode: str, sekarang_iso: str) -> Optional[dict]:
    with database.buka() as kon:
        detail = harian_putusan.detail(kon, kode, sekarang_iso)
        if detail is None:
            return None
        order = kon.execute("SELECT dibuat,kedaluwarsa,rupiah FROM harian_order WHERE id=?", (kode,)).fetchone()
        refund = harian_refund.baca(kon, kode)
        jam = _jam_order(kon, pl.LEDGER_HARIAN, kode)
    status = semua.status_seragam(semua.JENIS_HARIAN, detail["status"])
    bukti = _bukti(detail["bukti"], semua.JENIS_HARIAN, kode, detail["keputusan"])
    dibuat, kedaluwarsa = (order["dibuat"], order["kedaluwarsa"]) if order else (None, None)
    return {"jenis": semua.JENIS_HARIAN, "order_id": kode, "siswa_id": detail["siswa_id"],
            "produk": semua.label_jenis(semua.JENIS_HARIAN), "paket": detail["paket"],
            "nominal": detail["nominal"], "rupiah": order["rupiah"] if order else None,
            "status": status, "status_mentah": detail["status"],
            "refund_nominal": (refund or {}).get("nominal"),
            "dibuat": dibuat, "kedaluwarsa": kedaluwarsa,
            "bukti": bukti, "keputusan": detail["keputusan"],
            "langkah": _langkah(dibuat, bukti, detail["keputusan"], kedaluwarsa, status, nominal=detail["nominal"],
                                jam=(jam, jam)),
            "jam_bayar": jam,
            # Refund hanya untuk order lunas yang belum direfund (status mentah = aktif).
            "bisa_refund": detail["status"] == hd.STATUS_AKTIF}


def _kelas(path_admin, kode: str, sekarang_iso: str) -> Optional[dict]:
    with kelas_store.buka(path_admin) as kon:
        detail = kelas_putusan.detail(kon, kode, sekarang_iso)
        if detail is None:
            return None
        order = kon.execute("SELECT dibuat,kedaluwarsa FROM kelas_order WHERE id=?", (kode,)).fetchone()
        tagihan = pengembalian_kelas.tagihan_refund_kelas(kon, kode) or {}
        refund = pengembalian_kelas.baca_refund_kelas(kon, kode)
        jam = _jam_order(kon, pl.LEDGER_KELAS, kode)
    # Refund kelas hanya catatan uang: paket tetap aktif, tetapi tampilan tagihan memakai label refund (sama dengan
    # daftar Pembayaran) supaya baris "Uang kembali" tampil dan tagihan tidak terbaca lunas biasa.
    mentah = d.STATUS_DIREFUND if refund is not None else detail["status"]
    status = semua.S_DIREFUND if refund is not None else semua.status_seragam(semua.JENIS_KELAS, detail["status"])
    bukti = _bukti(detail["bukti"], semua.JENIS_KELAS, kode, detail["keputusan"])
    dibuat, kedaluwarsa = (order["dibuat"], order["kedaluwarsa"]) if order else (None, None)
    return {"jenis": semua.JENIS_KELAS, "order_id": kode, "siswa_id": detail["siswa_id"],
            "produk": semua.label_jenis(semua.JENIS_KELAS), "paket": semua._paket_kelas(detail["kode_paket"]),
            "nominal": detail["total"], "status": status, "dibuat": dibuat, "kedaluwarsa": kedaluwarsa,
            "bukti": bukti, "keputusan": detail["keputusan"],
            "langkah": _langkah(dibuat, bukti, detail["keputusan"], kedaluwarsa, status, refund=refund is not None,
                                nominal=detail["total"], jam=(jam, jam)),
            "jam_bayar": jam, "status_mentah": mentah, "rupiah": tagihan.get("tagihan"),
            "refund_nominal": (refund or {}).get("nominal"),
            # Refund hanya catatan uang: paket tetap aktif sesudahnya, jadi gerbangnya juga "belum ada catatan refund".
            "bisa_refund": detail["status"] == kd.STATUS_AKTIF and refund is None}


def _lomba(kode: str, sekarang_iso: str) -> Optional[dict]:
    with database.buka() as kon:
        detail = lomba_paket_putusan.detail(kon, kode, sekarang_iso)
        if detail is None:
            return None
        direfund = detail["status"] == ld.STATUS_DIREFUND
        jam = _jam_order(kon, pl.LEDGER_LOMBA, kode)
    status = semua.status_seragam(semua.JENIS_LOMBA, detail["status"])
    bukti = _bukti(detail["bukti"], semua.JENIS_LOMBA, kode, detail["keputusan"])
    return {"jenis": semua.JENIS_LOMBA, "order_id": kode, "siswa_id": detail["siswa_id"],
            "produk": semua.label_jenis(semua.JENIS_LOMBA), "paket": "%s · %s" % (detail["event"], detail["paket"]),
            "nominal": detail["nominal"], "rupiah": detail["rupiah"], "status": status,
            "status_mentah": detail["status"], "refund_nominal": detail["refund_nominal"],
            "dibuat": detail["dibuat"], "kedaluwarsa": detail["kedaluwarsa"],
            "bukti": bukti, "keputusan": detail["keputusan"],
            "langkah": _langkah(detail["dibuat"], bukti, detail["keputusan"], detail["kedaluwarsa"], status,
                                refund=direfund, nominal=detail["nominal"], jam=(jam, jam)),
            "jam_bayar": jam,
            "bisa_refund": detail["status"] == ld.STATUS_LUNAS}


def baca(path_admin, kode, sekarang_iso: str) -> Optional[dict]:
    """Detail satu tagihan (dict baru) atau None bila kodenya tidak dikenal jenisnya/order tidak ditemukan.

    Galat baca ledger diteruskan ke pemanggil (pola halaman admin lain: 503 jujur, bukan halaman kosong).
    """
    kode = periksa_kode(kode)
    jenis = jenis_dari_kode(kode)
    if jenis == semua.JENIS_PETA:
        return _peta(path_admin, kode, sekarang_iso)
    if jenis == semua.JENIS_HARIAN:
        return _harian(kode, sekarang_iso)
    if jenis == semua.JENIS_LOMBA:
        return _lomba(kode, sekarang_iso)
    return _kelas(path_admin, kode, sekarang_iso)
