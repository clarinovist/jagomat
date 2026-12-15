"""Render Paket Lomba untuk orang tua: kartu pilih paket (mockup U2/U3) dan isi halaman Pembayaran. Murni render.

Harga hanya dari katalog (kartu) atau ledger (tagihan). Kartu hanya menyebut sapaan guru dan sisa pertemuan; id order les
dan id guru tidak pernah dirender. Token form terikat `sidik` penawaran yang sedang dilihat.
"""
from __future__ import annotations

import datetime
import html
from typing import Callable, Optional

import harian_langganan_pages as lh
import lomba_paket_beli as beli
import lomba_paket_dasar as dasar
import pembayaran_pages as byr
import schema_lomba_paket as sk
from contest_format import tanggal_panjang
from pesanan_transfer_pages import rupiah

RUTE = "/murid/paket-lomba"
RUTE_BUAT = RUTE + "/buat"
RUTE_BUKTI = RUTE + "/bukti"
AKSI_BELI = "lombapaket_beli:"
AKSI_BUKTI = "lombapaket_bukti"
RUTE_ORTU = "/murid/orang-tua"
COPY_UPGRADE = "Upgrade ke %s"
COPY_TUNGGU_MINI = "Bisa dibeli setelah masa Mini Class selesai."
COPY_GAGAL = "Paket atau harganya berubah. Buka lagi halaman orang tua, lalu pilih paketnya. Belum ada tagihan yang dibuat."
COPY_PENUH = "Tagihan belum bisa dibuat sekarang. Coba lagi besok atau hubungi tim."
COPY_LUNAS = ("Mode Lomba sudah aktif", "Anak bisa mulai berlatih dari berandanya.")
COPY_LUNAS_TUTUP = ("Pembayaran diterima", "Lomba ini sudah selesai atau ditutup. Hubungi tim untuk memindahkan paketnya.")
COPY_SETELAH = ("Mode Lomba anak langsung aktif", "Terbuka sampai hari lomba.")
_TAHAP = {dasar.STATUS_BELUM_BAYAR: byr.TAHAP_BAYAR, dasar.STATUS_MENUNGGU: byr.TAHAP_PERIKSA,
          dasar.STATUS_DITOLAK: byr.TAHAP_TOLAK, dasar.STATUS_LUNAS: byr.TAHAP_LUNAS}


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def _label_pil(tawar: beli.Penawaran, paket, guru: str, sisa: int) -> tuple:
    """(judul, keterangan) satu pil. Upgrade memakai sisa pertemuan les, bukan jumlah pertemuan paket."""
    if tawar.jenis != sk.JENIS_UPGRADE:
        return "%d pertemuan" % paket.pertemuan, ""
    bersama = "Bersama %s" % guru if guru else "Lanjut les Private"
    teks_sisa = "Sisa %d pertemuan" % sisa
    return (bersama, teks_sisa) if len(tawar.paket) == 1 else (paket.nama, "%s · %s" % (bersama, teks_sisa.lower()))


def _pil(tawar: beli.Penawaran, paket, guru: str, sisa: int, terpilih: bool) -> str:
    judul, ket = _label_pil(tawar, paket, guru, sisa)
    kecil = "<small>%s</small>" % _e(ket) if ket else ""
    return ('<label class="ortu-pil-lomba"><input type="radio" name="paket" value="%d"%s required>'
            '<span>%s%s</span><b>%s</b></label>'
            % (paket.id, " checked" if terpilih else "", _e(judul), kecil, _e(rupiah(tawar.harga(paket)))))


def kartu_pilih(tawar: beli.Penawaran, token: Callable[[str], str], guru: str = "", sisa: int = 0) -> str:
    """Satu kartu per event: pil paket lalu satu tombol bayar. Les Mini: keterangan saja, tanpa tombol."""
    upgrade = tawar.jenis == sk.JENIS_UPGRADE
    judul = COPY_UPGRADE % tawar.event if upgrade else tawar.event
    if not tawar.paket:
        isi = "<p>%s</p>" % _e(COPY_TUNGGU_MINI)
    else:
        pil = "".join(_pil(tawar, p, guru, sisa, i == 0) for i, p in enumerate(tawar.paket))
        isi = ('<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
               '<fieldset class="ortu-pilih-lomba"><legend class="ceria-sr">Pilih paket</legend>%s</fieldset>'
               '<button class="ortu-tombol-st" type="submit">%s</button></form>'
               % (RUTE_BUAT, _e(token(AKSI_BELI + tawar.sidik)), pil, "Bayar upgrade" if upgrade else "Bayar"))
    return ('<section class="ortu-kartu-st ortu-paket-lomba" id="ortu-paket-lomba-%s"><h2>%s</h2>%s</section>'
            % (_e(tawar.event_id), _e(judul), isi))


def kartu_tagihan(tagihan: beli.Tagihan) -> str:
    """Tagihan berjalan di halaman orang tua: status dan satu tombol ke Pembayaran."""
    status = byr.COPY_LENCANA[_TAHAP[tagihan.status]][1]
    return ('<section class="ortu-kartu-st ortu-paket-lomba" id="ortu-paket-lomba-tagihan"><h2>%s</h2>'
            '<p>%s · <b>%s</b></p><a class="ortu-tombol-st" href="%s">Buka pembayaran</a></section>'
            % (_e(tagihan.event), _e(status), _e(rupiah(tagihan.nominal)), RUTE))


def _rincian(t: beli.Tagihan, guru: str, sisa: Optional[int]) -> tuple:
    baris = [("Paket", t.nama)]
    if t.jenis == sk.JENIS_PENUH:
        baris.append(("Bimbingan", "%d pertemuan Private" % t.pertemuan))
    else:
        baris.append(("Bimbingan", "Lanjut les Private" + (" bersama %s" % guru if guru else "")))
        if sisa is not None:
            baris.append(("Sisa pertemuan", str(sisa)))
    if t.tanggal:
        baris.append(("Hari lomba", tanggal_panjang(datetime.date.fromisoformat(t.tanggal))))
    return tuple(baris)


def halaman_bayar(t: beli.Tagihan, rekening, token: Callable[[str], str], identitas, *, aktif: bool = True,
                  guru: str = "", sisa: Optional[int] = None) -> bytes:
    """Halaman Pembayaran bersama untuk satu tagihan. `aktif` = Mode Lomba menyala (hanya dipakai saat lunas)."""
    batas = t.jumlah_bukti >= dasar.MAKS_BUKTI and t.status in (dasar.STATUS_BELUM_BAYAR, dasar.STATUS_DITOLAK)
    teks = byr.COPY_TOMBOL_UNGGAH_ULANG if t.status == dasar.STATUS_DITOLAK else byr.COPY_TOMBOL_UNGGAH
    unggah = byr.FormAksi(RUTE_BUKTI, token(AKSI_BUKTI), teks) if t.boleh_unggah and rekening is not None else None
    data = byr.Pembayaran(
        produk=t.event, keterangan="Paket Lomba", tahap=_TAHAP[t.status], untuk=identitas.nama, kelas=identitas.kelas,
        kode_murid=identitas.kode_murid, ikon="kelas", rincian=_rincian(t, guru, sisa), baris=((t.nama, t.rupiah),),
        nominal=t.nominal, rekening=lh._rekening_baris(rekening) if rekening is not None else (), batas=t.kedaluwarsa,
        alasan_tolak=t.alasan_tolak or "", form_unggah=unggah, batas_unggah=batas, setelah_lunas=COPY_SETELAH,
        tahap_akhir="Lunas, Mode Lomba aktif" if aktif else "", lunas=COPY_LUNAS if aktif else COPY_LUNAS_TUTUP,
        tombol_lunas=(byr.COPY_TOMBOL_ORTU, RUTE_ORTU), waktu=(t.dibuat, t.bukti_terakhir, t.diputuskan))
    return lh._bungkus(byr.isi(data), byr.COPY_JUDUL, topbar_produk="Lomba · %s" % t.nama)


def halaman_info(judul: str, teks: str) -> bytes:
    """Pesan tetap dengan satu jalan kembali ke halaman orang tua."""
    return lh._bungkus('<section class="lg-kartu"><h2>%s</h2><p>%s</p></section><p class="lg-kembali">'
                       '<a href="%s">Kembali ke halaman orang tua</a></p>' % (_e(judul), _e(teks), RUTE_ORTU), "Paket Lomba")
