"""Primitive domain penghapusan seluruh keluarga yang fail-closed.

Primitive tidak merangkai ``hapus_akun_guru``. Eksekusi hanya mengubah salinan
bundle coherent yang sudah divalidasi; hasilnya adalah bundle kandidat privat
untuk cutover terkontrol. Bukti belajar, receipt, journal, dan ledger immutable
tetap byte-value utuh. Identitas aktif diputus lewat pseudonim operasi.
"""
from __future__ import annotations

import contextlib
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time
from typing import Optional, Tuple

import admin_accounts
import admin_backup
import admin_contracts as c
import admin_ortu_layanan
import admin_registration
import admin_service
import admin_store
import ai_store
import assistant_schema
import auth
import cek_gratis
import contest_belajar_selesai
import contest_fokus
import contest_ragu
import database
import kontak_akun
import cek_ulang
import lencana_anak
import ulangi_salah
import kode_murid
import wa_tanda
import tugas_ragu
import xp_bonus


MATRIS_RETENSI = (
    ("akun login, sesi login, profil aktif, lampiran, chat, memori, persetujuan", "hapus"),
    ("jawaban/diagnosis aktif dan mapping analitik opsional", "hapus"),
    ("tanda terima pendaftaran mode anak milik profil yang ikut dihapus", "hapus (jumlah dicatat di receipt operasi)"),
    ("akun orang tua tanpa anak lain: akun, nomor login, PIN, dan sesinya", "hapus"),
    ("jejak sambungan akun orang tua ke anak (id acak)", "cabut, pertahankan jejak"),
    ("bukti belajar serta arsip pengiriman append-only", "anonimkan"),
    ("jurnal aksi lembaga (baris tetap, id akun guru dipseudonimkan)", "anonimkan"),
    ("receipt/journal operasi dan ledger layanan/finansial immutable", "pertahankan"),
    ("konfigurasi global dan agregat tanpa mapping keluarga", "pertahankan"),
)


class PenghapusanDitolak(RuntimeError):
    """Precondition penghapusan belum aman atau state berubah."""


@dataclass(frozen=True)
class InventarisKeluarga:
    target_id: str
    target_revisi: int
    jumlah_profil: int
    jumlah_sesi: int
    jumlah_sesi_berbukti: int
    jumlah_lampiran: int
    jumlah_chat: int
    jumlah_ledger_layanan: int
    jumlah_analitik: int
    sidik: str
    matriks: Tuple[Tuple[str, str], ...] = MATRIS_RETENSI
    jumlah_sambungan_ortu: int = 0


@dataclass(frozen=True)
class HasilPenghapusan:
    operasi_id: str
    status: str
    bundle_hasil: str
    pseudonim: str
    inventaris_sidik: str
    backup_id: str
    baru_dieksekusi: bool
    sesi_dicabut: int = 0


def _tabel(kon, nama: str) -> bool:
    return kon.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)
    ).fetchone() is not None


def _hitung(kon, sql: str, arg=()) -> int:
    return int(kon.execute(sql, arg).fetchone()[0])


def _pendamping_punya_chat(path) -> bool:
    """Berkas DB Pendamping ada DAN tabel `chat` masih ada. Berkas dicek dulu: `buka()` membuat berkas kosong bila
    belum ada, dan tabel bisa hilang setelah tahap drop AI/Pendamping."""
    if not Path(path).exists():
        return False
    with assistant_schema.buka(path) as kon:
        return _tabel(kon, "chat")


def _jumlah_chat(path, target_id: str) -> int:
    if not _pendamping_punya_chat(path):
        return 0
    with assistant_schema.buka(path) as kon:
        return _hitung(kon, "SELECT COUNT(*) FROM chat WHERE account_id=?", (target_id,))


def _target(path_auth, target_id: str):
    cocok = [a for a in auth.muat_akun(Path(path_auth)) if a.get("id_akun") == target_id]
    if len(cocok) != 1 or cocok[0].get("peran", "guru") != "guru":
        raise PenghapusanDitolak("keluarga tidak tersedia")
    return cocok[0]


def _sidik(nilai) -> str:
    return hashlib.sha256(json.dumps(
        nilai, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")).hexdigest()


def _jumlah_admin(kon, target_id: str) -> tuple[int, int]:
    ledger = 0
    for tabel in (
        "langganan_enrollment", "langganan_cakupan", "langganan_invoice",
        "langganan_receipt", "langganan_grant", "paket_akun", "paket_invoice",
        "paket_receipt", "paket_grant", "kuota_pendamping_jendela",
        "kuota_pendamping_operasi", "penutupan_tagihan",
    ):
        if _tabel(kon, tabel):
            ledger += _hitung(
                kon, 'SELECT COUNT(*) FROM "%s" WHERE akun_id=?' % tabel,
                (target_id,),
            )
    analitik = (
        _hitung(kon, "SELECT COUNT(*) FROM kpi_peserta WHERE akun_id=?", (target_id,))
        if _tabel(kon, "kpi_peserta") else 0
    )
    if _tabel(kon, 'sensor_peserta'):
        analitik += _hitung(kon, 'SELECT COUNT(*) FROM sensor_peserta WHERE akun_id=?', (target_id,))
    return ledger, analitik


def preview(path_belajar, path_auth, path_admin, path_ai, path_pendamping,
            *, target_id: str) -> InventarisKeluarga:
    """Inventaris agregat lintas empat DB + auth, tanpa menyalin isi keluarga."""
    target = _target(path_auth, target_id)
    pemilik = target["pengguna"]
    uri = Path(path_belajar).resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as kon:
        profil = _hitung(kon, "SELECT COUNT(*) FROM siswa WHERE pemilik=?", (pemilik,))
        sesi = _hitung(kon, "SELECT COUNT(*) FROM sesi s JOIN siswa w ON w.id=s.siswa_id WHERE w.pemilik=?", (pemilik,))
        berbukti = _hitung(kon, "SELECT COUNT(DISTINCT kh.sesi_id) FROM konfirmasi_hasil kh JOIN sesi s ON s.id=kh.sesi_id JOIN siswa w ON w.id=s.siswa_id WHERE w.pemilik=?", (pemilik,))
        lampiran = _hitung(kon, "SELECT COUNT(*) FROM lampiran l JOIN sesi s ON s.id=l.sesi_id JOIN siswa w ON w.id=s.siswa_id WHERE w.pemilik=?", (pemilik,))
        sambungan = _sambungan_ortu(kon, pemilik)
    chat = _jumlah_chat(path_pendamping, target_id)
    with admin_store.buka_baca(path_admin) as kon:
        ledger_admin, analitik = _jumlah_admin(kon, target_id)
    with ai_store.buka(path_ai) as kon:
        ledger_ai = _hitung(kon, "SELECT COUNT(*) FROM ledger WHERE bucket_akun=?", (pemilik,))
    nilai = (target_id, auth.revisi_auth(target), profil, sesi, berbukti,
             lampiran, chat, ledger_admin + ledger_ai, analitik)
    return InventarisKeluarga(*nilai, _sidik(nilai + (sambungan,)), jumlah_sambungan_ortu=len(sambungan))


def _sambungan_ortu(kon, pemilik: str) -> tuple:
    """(siswa_id, id akun orang tua) yang aktif untuk anak keluarga ini; ikut sidik inventaris."""
    if not _tabel(kon, "wali_anak"):
        return ()
    return tuple((int(b[0]), b[1]) for b in kon.execute(
        "SELECT w.siswa_id, w.id_akun FROM wali_anak w JOIN siswa s ON s.id=w.siswa_id "
        "WHERE s.pemilik=? AND w.dicabut IS NULL ORDER BY w.siswa_id", (pemilik,)))


def _pseudonim(perintah: c.PerintahHapusKeluarga) -> str:
    return "keluarga_dihapus_" + hashlib.sha256(
        (perintah.operasi_id + ":" + perintah.target_id).encode("ascii")
    ).hexdigest()[:24]


def _copy_live(paths, tujuan: Path) -> dict:
    """Salin state live setelah backup exact lolos; caller produksi wajib write-hold."""
    nama = admin_backup.BERKAS_WAJIB
    sumber = {
        "belajar": Path(paths["belajar"]), "auth": Path(paths["auth"]),
        "admin": Path(paths["admin"]), "ai": Path(paths["ai"]),
        "pendamping": Path(paths["pendamping"]),
    }
    hasil = {}
    for jenis, asal in sumber.items():
        dst = tujuan / nama[jenis]
        if jenis == "auth":
            dst.write_bytes(asal.read_bytes())
        else:
            src = sqlite3.connect(asal.resolve().as_uri() + "?mode=ro", uri=True)
            out = sqlite3.connect(str(dst))
            try:
                src.backup(out)
                # Snapshot harus portabel: DELETE + tanpa sidecar. Tanpa ini
                # salinan ber-header WAL tidak bisa dibaca mode=ro.
                mode = str(out.execute("PRAGMA journal_mode=DELETE").fetchone()[0]).lower()
                if mode != "delete":
                    raise PenghapusanDitolak("salinan state bukan mode DELETE")
                out.commit()
            finally:
                out.close(); src.close()
            for akhiran in ("-wal", "-shm"):
                samping = dst.with_name(dst.name + akhiran)
                if samping.exists():
                    samping.unlink()
        dst.chmod(0o600)
        hasil[jenis] = dst
    return hasil


def _arsip_belajar(kon, siswa_ids) -> set[int]:
    if not siswa_ids:
        return set()
    q = ",".join("?" for _ in siswa_ids)
    hasil = {
        int(r[0]) for r in kon.execute(
            "SELECT DISTINCT kh.sesi_id FROM konfirmasi_hasil kh JOIN sesi s ON s.id=kh.sesi_id WHERE s.siswa_id IN (%s)" % q,
            siswa_ids,
        )
    }
    hasil.update(int(r[0]) for r in kon.execute(
        "SELECT DISTINCT sesi_id FROM kejadian_belajar WHERE siswa_id IN (%s) AND sesi_id IS NOT NULL" % q,
        siswa_ids,
    ))
    hasil.update(int(r[0]) for r in kon.execute(
        "SELECT DISTINCT bf.sesi_id FROM bukti_fokus bf JOIN sesi s ON s.id=bf.sesi_id WHERE s.siswa_id IN (%s)" % q,
        siswa_ids,
    ))
    return hasil


# Pelaku baris jurnal lembaga yang ditulis hapus keluarga (bukan id akun admin; tampil "tidak dikenal").
OLEH_HAPUS_KELUARGA = "hapus_keluarga"
ALASAN_HAPUS_KELUARGA = "hapus data keluarga"


def _jurnal_lembaga_dihapus(kon, pemilik: str, pseudonim: str, jumlah_anak: int) -> None:
    """Jejak durable pembubaran/pelepasan lembaga akibat hapus keluarga, sebelum DELETE di transaksi yang sama.

    Lembaga milik guru ini = `bubarkan`; keanggotaannya di lembaga lain = `lepas`. Id guru langsung
    pseudonim, pelaku = penanda sistem, jumlah = anak guru itu (sama seperti aksi admin). Tanpa nama atau kontak.
    """
    if not _tabel(kon, "lembaga_jurnal"):
        return
    baris = [("bubarkan", int(r[0])) for r in kon.execute(
        "SELECT id FROM lembaga WHERE pemilik=? ORDER BY id", (pemilik,))]
    baris += [("lepas", int(r[0])) for r in kon.execute(
        "SELECT lembaga_id FROM anggota_lembaga WHERE guru=? AND lembaga_id NOT IN "
        "(SELECT id FROM lembaga WHERE pemilik=?) ORDER BY lembaga_id", (pemilik, pemilik))]
    for aksi, lembaga_id in baris:
        kon.execute("INSERT INTO lembaga_jurnal (aksi, lembaga_id, guru_akun, oleh, jumlah_anak) VALUES (?,?,?,?,?)",
                    (aksi, lembaga_id, pseudonim, OLEH_HAPUS_KELUARGA, jumlah_anak))


def _ubah_lembaga(kon, pemilik: str, pseudonim: str) -> None:
    """Lepas keanggotaan, bubarkan lembaga milik guru ini, pseudonimkan jejak pindah.

    Anggota lembaga yang dibubarkan tetap memegang anak mereka (``siswa.pemilik``
    tidak disentuh); hanya nama guru di jejak pindah yang dipseudonimkan, sama
    seperti ``tinjauan_guru.guru``.
    """
    if not _tabel(kon, "lembaga"):
        return
    kon.execute("DELETE FROM anggota_lembaga WHERE guru=?", (pemilik,))
    kon.execute("DELETE FROM anggota_lembaga WHERE lembaga_id IN "
                "(SELECT id FROM lembaga WHERE pemilik=?)", (pemilik,))
    kon.execute("DELETE FROM lembaga WHERE pemilik=?", (pemilik,))
    for kolom in ("dari", "ke", "oleh"):
        kon.execute('UPDATE pindah_siswa SET "%s"=? WHERE "%s"=?' % (kolom, kolom),
                    (pseudonim, pemilik))


def _ubah_jurnal_lembaga(kon, target_id: str, pseudonim: str) -> None:
    """Pseudonimkan id akun guru di jurnal lembaga (append-only: hanya kolom identitas yang boleh berubah).

    Jurnal menyimpan id akun, bukan nama login, jadi kuncinya target_id. Kolom inti (aksi, lembaga,
    jumlah, waktu) dijaga trigger lembaga_jurnal_tolak_ubah_inti; baris tidak dihapus.
    """
    if not _tabel(kon, "lembaga_jurnal"):
        return
    for kolom in ("guru_akun", "oleh"):
        kon.execute('UPDATE lembaga_jurnal SET "%s"=? WHERE "%s"=?' % (kolom, kolom), (pseudonim, target_id))


def _hapus_kontak(kon, target_id: str) -> None:
    """Hapus kontak WhatsApp milik keluarga target (kunci ``id_akun``).

    Basis lama tanpa tabel kontak dilewati. Kontak keluarga lain tidak disentuh;
    kontak yatim yang lolos tetap disapu ``kontak_akun.sapu_kontak``.
    """
    if _tabel(kon, "kontak_akun"):
        kontak_akun.hapus(kon, target_id)


def _hapus_lomba(kon, siswa_ids) -> None:
    """Hapus seluruh data Latihan Lomba anak-anak target (sesi, soal beku, jawaban, penugasan, akses manual, hasil resmi).

    Siswa hanya dianonimkan (barisnya tidak dihapus), jadi cascade FK tidak berlaku; anak anonim
    tidak boleh menyisakan jawaban, nilainya, penugasan Mode Lomba, atau hasil resmi. Dihapus eksplisit dari anak ke
    induk; basis lama tanpa tabel lomba dilewati per tabel. Anak keluarga lain tidak disentuh.
    """
    if not siswa_ids:
        return
    q = ",".join("?" for _ in siswa_ids)
    if _tabel(kon, "lomba_sesi"):
        sesi = "(SELECT id FROM lomba_sesi WHERE siswa_id IN (%s))" % q
        kon.execute("DELETE FROM lomba_jawaban WHERE sesi_id IN " + sesi, siswa_ids)
        kon.execute("DELETE FROM lomba_soal WHERE sesi_id IN " + sesi, siswa_ids)
        kon.execute("DELETE FROM lomba_sesi WHERE siswa_id IN (%s)" % q, siswa_ids)
    if _tabel(kon, "lomba_penugasan"):
        kon.execute("DELETE FROM lomba_penugasan WHERE siswa_id IN (%s)" % q, siswa_ids)
    if _tabel(kon, "lomba_akses_manual"):
        kon.execute("DELETE FROM lomba_akses_manual WHERE siswa_id IN (%s)" % q, siswa_ids)
    if _tabel(kon, "lomba_hasil_resmi"):
        kon.execute("DELETE FROM lomba_hasil_resmi WHERE siswa_id IN (%s)" % q, siswa_ids)


# Ledger finansial Latihan Harian (harian_order, harian_tagihan, harian_verifikasi, harian_akses, harian_refund)
# dan Paket Lomba (lombapaket_order, _tagihan, _bukti, _verifikasi, _bukti_hapus, _refund)
# tidak dihapus di sini; masuk baris matriks "ledger layanan/finansial immutable" (pertahankan).
def _hapus_harian(kon, siswa_ids) -> None:
    """Hapus seluruh data Latihan Harian anak-anak target (jawaban, soal beku, sesi).

    Siswa hanya dianonimkan, jadi cascade FK tidak berlaku (pola sama dengan `_hapus_lomba`). Dihapus eksplisit
    dari anak ke induk; basis lama tanpa tabel harian dilewati. Anak keluarga lain tidak disentuh.
    """
    if not siswa_ids or not _tabel(kon, "harian_sesi"):
        return
    q = ",".join("?" for _ in siswa_ids)
    sesi = "(SELECT id FROM harian_sesi WHERE siswa_id IN (%s))" % q
    kon.execute("DELETE FROM harian_jawaban WHERE sesi_id IN " + sesi, siswa_ids)
    kon.execute("DELETE FROM harian_soal WHERE sesi_id IN " + sesi, siswa_ids)
    kon.execute("DELETE FROM harian_sesi WHERE siswa_id IN (%s)" % q, siswa_ids)
    import harian_kunci_store
    harian_kunci_store.hapus_untuk_siswa(kon, siswa_ids)


def _hapus_peta_laporan(kon, siswa_ids) -> None:
    """Hapus laporan Peta (draf dan terbit) anak-anak target: snapshot hasil cek dan catatan Guru tentang anak.

    Siswa hanya dianonimkan, jadi cascade FK tidak berlaku (pola sama dengan `_hapus_harian`); tabel sengaja tanpa
    trigger DELETE sehingga laporan terbit pun terhapus. Basis lama tanpa tabel dilewati. Anak keluarga lain tidak disentuh.
    """
    if not siswa_ids or not _tabel(kon, "peta_laporan"):
        return
    q = ",".join("?" for _ in siswa_ids)
    kon.execute("DELETE FROM peta_laporan WHERE siswa_id IN (%s)" % q, siswa_ids)


def _hapus_laporan_ortu(kon, siswa_ids) -> None:
    """Hapus laporan orang tua (draf dan terbit) beserta tautannya untuk anak-anak target.

    Siswa hanya dianonimkan, jadi cascade FK tidak berlaku (pola sama dengan `_hapus_harian`); tanpa ini tautan lama
    tetap membuka catatan Guru dan hasil belajar anak dengan nama samaran. Tautan dihapus lebih dulu, lalu laporan
    (FK komposit tautan -> laporan). Tiap tabel dicek sendiri: basis lama tanpa tabel dilewati. Anak keluarga lain
    tidak disentuh.
    """
    if not siswa_ids:
        return
    q = ",".join("?" for _ in siswa_ids)
    if _tabel(kon, "tautan_laporan"):
        kon.execute("DELETE FROM tautan_laporan WHERE siswa_id IN (%s)" % q, siswa_ids)
    if _tabel(kon, "laporan_ortu"):
        kon.execute("DELETE FROM laporan_ortu WHERE siswa_id IN (%s)" % q, siswa_ids)


def _hapus_cek(kon, target_id: str, siswa_ids) -> None:
    """Hapus baris cek gratis keluarga target (kunci ``id_akun`` atau anaknya).

    Sesi cek ikut terhapus bersama sesi lain keluarga; basis lama tanpa tabel cek
    dilewati. Cek keluarga lain tidak disentuh.
    """
    if _tabel(kon, "cek_gratis"):
        cek_gratis.hapus_cek_keluarga(kon, target_id, siswa_ids)


def _ubah_belajar(path, pemilik: str, target_id: str, pseudonim: str, *, sekarang: Optional[int] = None):
    with database.buka(path) as kon:
        kon.execute("BEGIN IMMEDIATE")
        siswa_ids = tuple(int(r[0]) for r in kon.execute(
            "SELECT id FROM siswa WHERE pemilik=?", (pemilik,)))
        terlindungi = _arsip_belajar(kon, siswa_ids)
        sesi_ids = tuple(int(r[0]) for r in kon.execute(
            "SELECT id FROM sesi WHERE siswa_id IN (%s)" % (
                ",".join("?" for _ in siswa_ids) or "NULL"), siswa_ids))
        for sesi_id in sesi_ids:
            if sesi_id not in terlindungi:
                database.hapus_sesi(kon, sesi_id)
        if siswa_ids:
            q = ",".join("?" for _ in siswa_ids)
            # Data aktif pada sesi terlindungi dibersihkan; snapshot/arsip tetap.
            kon.execute("DELETE FROM diagnosis WHERE jawaban_id IN (SELECT j.id FROM jawaban j JOIN sesi_soal ss ON ss.id=j.sesi_soal_id JOIN sesi s ON s.id=ss.sesi_id WHERE s.siswa_id IN (%s))" % q, siswa_ids)
            kon.execute("DELETE FROM jawaban WHERE sesi_soal_id IN (SELECT ss.id FROM sesi_soal ss JOIN sesi s ON s.id=ss.sesi_id WHERE s.siswa_id IN (%s))" % q, siswa_ids)
            kon.execute("DELETE FROM lampiran WHERE sesi_id IN (SELECT id FROM sesi WHERE siswa_id IN (%s))" % q, siswa_ids)
            if _tabel(kon, "operasi_foto_baca"):
                # Receipt foto durable tidak dihapus; identity link-nya diputus.
                kon.execute("UPDATE operasi_foto_baca SET akun_id=? WHERE akun_id=?",
                            (pseudonim, target_id))
            # Tinjauan aktif boleh dianonimkan. Konfirmasi/snapshot append-only
            # tidak diubah; identitas guru historis tetap bagian ledger bukti.
            kon.execute("UPDATE tinjauan_guru SET guru=? WHERE sesi_soal_id IN (SELECT ss.id FROM sesi_soal ss JOIN sesi s ON s.id=ss.sesi_id WHERE s.siswa_id IN (%s))" % q, (pseudonim, *siswa_ids))
            for urutan, siswa_id in enumerate(siswa_ids, 1):
                kon.execute("UPDATE siswa SET nama=?,pemilik=? WHERE id=?",
                            ("Dihapus-%d" % urutan, pseudonim, siswa_id))
        _jurnal_lembaga_dihapus(kon, pemilik, pseudonim, len(siswa_ids))
        _ubah_lembaga(kon, pemilik, pseudonim)
        _ubah_jurnal_lembaga(kon, target_id, pseudonim)
        _hapus_kontak(kon, target_id)
        _hapus_cek(kon, target_id, siswa_ids)
        contest_ragu.hapus_siswa(kon, siswa_ids)     # sebelum sesi lomba dihapus (urutan: tanda ragu dulu)
        contest_fokus.hapus_siswa(kon, siswa_ids)    # tanda Latihan Fokus juga sebelum sesi lomba dihapus
        contest_belajar_selesai.hapus_siswa(kon, siswa_ids)   # tanda Sudah Belajar jenis soal (tanpa sesi lomba)
        _hapus_lomba(kon, siswa_ids)
        ulangi_salah.hapus_siswa(kon, siswa_ids)
        xp_bonus.hapus_siswa(kon, siswa_ids)
        _hapus_harian(kon, siswa_ids)
        _hapus_peta_laporan(kon, siswa_ids)
        _hapus_laporan_ortu(kon, siswa_ids)
        tugas_ragu.hapus_siswa(kon, siswa_ids)
        lencana_anak.hapus_siswa(kon, siswa_ids)
        cek_ulang.hapus_siswa(kon, siswa_ids)
        wa_tanda.hapus_siswa(kon, siswa_ids)
        kode_murid.hapus_siswa(kon, siswa_ids)
        admin_ortu_layanan.lepas_anak(kon, siswa_ids, OLEH_HAPUS_KELUARGA, ALASAN_HAPUS_KELUARGA,
                                      int(time.time()) if sekarang is None else sekarang)
        if kon.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise PenghapusanDitolak("integritas basis belajar gagal")
        return siswa_ids


def _hapus_registrasi_anak(path, siswa_ids) -> int:
    """Hapus tanda terima pendaftaran mode anak milik profil yang ikut dihapus.

    Login anak dihapus dan profilnya dianonimkan, jadi receipt yang menunjuk keduanya tidak bisa lagi
    konsisten; menyisakannya membuat validasi bundle menolak seluruh hasil. Trigger immutable sengaja
    dilepas HANYA di dalam transaksi ini lalu dipulihkan dari SQL yang dibaca sendiri, sehingga skema
    akhirnya identik (dibuktikan `admin_registration.validasi_schema_profil`); jumlah yang dihapus
    dicatat di receipt operasi, bukan isi anak.
    """
    if not siswa_ids:
        return 0
    with database.buka(path) as kon:
        if not _tabel(kon, "registrasi_profil_anak"):
            return 0
        kon.execute("BEGIN IMMEDIATE")
        q = ",".join("?" for _ in siswa_ids)
        jumlah = _hitung(kon, "SELECT COUNT(*) FROM registrasi_profil_anak WHERE siswa_id IN (%s)" % q,
                         siswa_ids)
        if not jumlah:
            return 0
        trigger = [r[0] for r in kon.execute(
            "SELECT sql FROM sqlite_master WHERE type='trigger' AND tbl_name='registrasi_profil_anak' "
            "AND name IN ('registrasi_profil_anak_tolak_delete','registrasi_profil_anak_tolak_update') "
            "ORDER BY name"
        ) if r[0]]
        if len(trigger) != 2:
            raise PenghapusanDitolak("trigger receipt pendaftaran tidak lengkap")
        kon.execute("DROP TRIGGER IF EXISTS registrasi_profil_anak_tolak_delete")
        kon.execute("DROP TRIGGER IF EXISTS registrasi_profil_anak_tolak_update")
        kon.execute("DELETE FROM registrasi_profil_anak WHERE siswa_id IN (%s)" % q, siswa_ids)
        for sql in trigger:
            kon.execute(sql)
        admin_registration.validasi_schema_profil(kon)
        if kon.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise PenghapusanDitolak("integritas basis belajar gagal")
        return jumlah


def _ubah_pendamping(path, target_id: str):
    if not _pendamping_punya_chat(path):
        return
    with assistant_schema.buka(path) as kon:
        kon.execute("BEGIN IMMEDIATE")
        chats = tuple(r[0] for r in kon.execute(
            "SELECT id FROM chat WHERE account_id=?", (target_id,)))
        for chat_id in chats:
            kon.execute("DELETE FROM tinjauan_usulan WHERE usulan_id IN (SELECT id FROM usulan_latihan WHERE chat_id=?)", (chat_id,))
            kon.execute("DELETE FROM usulan_latihan WHERE chat_id=?", (chat_id,))
            kon.execute("DELETE FROM operasi WHERE chat_id=?", (chat_id,))
            kon.execute("UPDATE memori SET sumber_chat_id=NULL WHERE sumber_chat_id=?", (chat_id,))
            kon.execute("DELETE FROM pesan WHERE chat_id=?", (chat_id,))
            kon.execute("DELETE FROM chat WHERE id=?", (chat_id,))
        for tabel in ("memori", "preferensi_memori", "persetujuan_konteks", "persetujuan"):
            kon.execute('DELETE FROM "%s" WHERE account_id=?' % tabel, (target_id,))
        if kon.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise PenghapusanDitolak("integritas Pendamping gagal")


def _ubah_ai(path, pemilik: str, pseudonim: str):
    with ai_store.buka(path) as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute("UPDATE ledger SET bucket_akun=? WHERE bucket_akun=?", (pseudonim, pemilik))


def _ubah_admin(path, target_id: str):
    # Ledger/journal immutable dipertahankan utuh. Hanya mapping analitik opsional
    # yang memang berkontrak hard-delete dihapus beserta detail cascade.
    with admin_store._transaksi(path) as kon:
        if _tabel(kon, "kpi_peserta"):
            kon.execute("DELETE FROM kpi_peserta WHERE akun_id=?", (target_id,))
        if _tabel(kon, "sensor_peserta"):
            kon.execute("DELETE FROM sensor_peserta WHERE akun_id=?", (target_id,))
        if _tabel(kon, 'policy_receipt'):
            kon.execute('DELETE FROM policy_receipt WHERE akun_id=?', (target_id,))


def _akun_murid_keluarga(akun: dict, siswa_ids) -> bool:
    return akun.get("peran") == "murid" and akun.get("siswa_id") in set(siswa_ids)


def _ubah_kontak_murid(path, id_akun_murid) -> None:
    """Hapus kontak akun murid anak target, setelah login-nya dibuang dari auth.

    Id tidak kanonik dilewati: ``kontak_akun.simpan`` tidak pernah menulis id itu.
    Basis tanpa tabel kontak juga dilewati, seperti ``_hapus_kontak``.
    """
    with database.buka(path) as kon:
        kon.execute("BEGIN IMMEDIATE")
        if not _tabel(kon, "kontak_akun"):
            return
        for id_akun in id_akun_murid:
            if auth.id_akun_sah(id_akun):
                kontak_akun.hapus(kon, id_akun)


def _ubah_auth(path, perintah: c.PerintahHapusKeluarga, pseudonim: str, siswa_ids):
    from json_storage import transaksi_json
    with transaksi_json(Path(path)) as tujuan:
        mentah, akun, _ = auth._baca_akun_untuk_tulis(tujuan)
        target = next((a for a in akun if a.get("id_akun") == perintah.target_id), None)
        if (target is None or target.get("peran", "guru") != "guru"
                or auth.revisi_auth(target) != perintah.target_revisi):
            raise PenghapusanDitolak("akun target berubah")
        # ID kanonis dipertahankan untuk ledger/receipt, tetapi credential
        # dibuang, nama login dipseudonimkan, revisi naik, dan autentikasi
        # menolak tombstone ``dinonaktifkan``.
        target["pengguna"] = pseudonim
        target.update(auth.buat_hash(hashlib.sha256(pseudonim.encode()).hexdigest()))
        target["revisi_auth"] = perintah.target_revisi + 1
        target["dinonaktifkan"] = True
        target.pop("nonaktif_admin", None)  # tombstone bukan nonaktif-admin: tidak boleh diaktifkan kembali
        murid_keluarga = [a for a in akun if _akun_murid_keluarga(a, siswa_ids)]
        akun = [a for a in akun if not _akun_murid_keluarga(a, siswa_ids)]
        hasil = auth._bungkus_akun(mentah, akun)
        for item in hasil.get("registrasi_profil", {}).values():
            if isinstance(item, dict) and item.get("akun_id") == perintah.target_id:
                item["alias_sidik"] = admin_registration._sidik_registrasi(
                    pseudonim.casefold())
                item["kredensial"] = auth.buat_hash(
                    hashlib.sha256((pseudonim + ":intent").encode()).hexdigest())
        # Anak yang mendaftar sendiri (mode anak) menyimpan intent + receipt publik berkunci login anak.
        # Login itu ikut dihapus, jadi pasangannya dilepas sekalian; menyisakannya membuat validasi
        # bundle menolak seluruh hasil. Jumlahnya dicatat di receipt operasi, bukan isi anak.
        intent_dihapus = 0
        profil_anak = hasil.get("registrasi_profil")
        if isinstance(profil_anak, dict):
            ids_siswa = set(siswa_ids)
            lepas = [op for op, item in profil_anak.items()
                     if isinstance(item, dict) and "pemilik_sidik" in item
                     and item.get("siswa_id") in ids_siswa]
            publik = hasil.get("operasi_registrasi")
            for op in lepas:
                profil_anak.pop(op, None)
                if isinstance(publik, dict):
                    publik.pop(op, None)
            intent_dihapus = len(lepas)
        auth._tulis_akun_atomik(hasil, tujuan)
    return tuple(a.get("id_akun") for a in murid_keluarga), intent_dihapus


def _sidik_akun(id_akun: str) -> str:
    return hashlib.sha256(id_akun.encode("ascii")).hexdigest()


def _sesi_terhapus(item: dict, target_id: str, sidik_ortu) -> bool:
    """Sesi milik akun target atau milik akun orang tua yang ikut dihapus (dikenali dari sidiknya)."""
    id_akun = item.get("id_akun")
    return id_akun == target_id or (type(id_akun) is str and _sidik_akun(id_akun) in sidik_ortu)


def _hitung_sesi(path_sesi, target_id: str, sidik_ortu=()) -> int:
    if path_sesi is None:
        return 0
    import sessions
    return sum(_sesi_terhapus(item, target_id, sidik_ortu)
               for item in sessions.muat(Path(path_sesi)).values())


def cabut_sesi_setelah_cutover(path_sesi, *, target_id: str,
                                receipt_path) -> int:
    """Cabut cookie hanya setelah operator memasang bundle hasil tervalidasi."""
    from json_storage import transaksi_json, tulis_json_atomik
    from sessions import _muat_untuk_tulis
    receipt = json.loads(Path(receipt_path).read_text(encoding="utf-8"))
    if receipt.get("status") != "succeeded" or receipt.get("target_sidik") != hashlib.sha256(target_id.encode("ascii")).hexdigest():
        raise PenghapusanDitolak("receipt cutover tidak cocok")
    sidik_ortu = frozenset(receipt.get("akun_orang_tua", {}).get("dihapus_sidik", ()))
    with transaksi_json(Path(path_sesi)) as tujuan:
        data = _muat_untuk_tulis(tujuan)
        sisa = {token: item for token, item in data.items()
                if not _sesi_terhapus(item, target_id, sidik_ortu)}
        jumlah = len(data) - len(sisa)
        if jumlah:
            tulis_json_atomik(sisa, tujuan)
        return jumlah


def _receipt_path(hasil_root: Path) -> Path:
    return hasil_root / "receipt.json"


def _baca_receipt(bundle_hasil: Path):
    path = _receipt_path(bundle_hasil)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _penghalang_rekonsiliasi(ringkasan) -> str:
    """Alasan penolakan bila bundle menyimpan pekerjaan yang belum selesai; "" = boleh jalan.

    Hanya pekerjaan setengah jadi yang menahan: operasi admin pending/uncertain, kuota Pendamping,
    foto, dan registrasi profil. ``RingkasanBackup.perlu_rekonsiliasi`` sengaja TIDAK dipakai apa adanya
    karena ikut menyala hanya karena ada baris tagihan langganan/paket; itu penanda bahwa restore bukan
    izin membuat tagihan baru, bukan tanda penulisan yang sedang berjalan. Ledger itu sendiri tetap
    dipertahankan utuh (matriks retensi), jadi menghapus keluarga tidak menyentuhnya.
    """
    if ringkasan.operasi_admin_pending or ringkasan.operasi_admin_uncertain:
        return "operasi admin yang belum selesai"
    if ringkasan.operasi_kuota_pending or ringkasan.operasi_kuota_unknown:
        return "operasi kuota Pendamping yang belum selesai"
    if ringkasan.operasi_foto_pending or ringkasan.operasi_foto_unknown:
        return "operasi foto yang belum selesai"
    if ringkasan.operasi_registrasi_profil_pending:
        return "registrasi profil yang belum selesai"
    return ""


def jalankan(path_belajar, path_auth, path_admin, path_ai, path_pendamping,
             *, bundle, bundle_hasil, perintah: c.PerintahHapusKeluarga,
             sekarang: int, path_sesi=None) -> HasilPenghapusan:
    """Buat bundle hasil privat; sumber aktif tidak pernah ditulis primitive."""
    if not isinstance(perintah, c.PerintahHapusKeluarga):
        raise PenghapusanDitolak("perintah penghapusan keluarga wajib")
    if perintah.verifikasi_independen is not True:
        raise PenghapusanDitolak("verifikasi independen wajib")
    admin_accounts.validasi_actor(path_auth, perintah)
    ringkasan = admin_backup.validasi_bundle(bundle, bundle_id=perintah.backup_id)
    penghalang = _penghalang_rekonsiliasi(ringkasan)
    if penghalang:
        raise PenghapusanDitolak("backup memiliki " + penghalang)
    awal = preview(path_belajar, path_auth, path_admin, path_ai, path_pendamping,
                   target_id=perintah.target_id)
    if awal.target_revisi != perintah.target_revisi or awal.sidik != perintah.inventaris_sidik:
        raise PenghapusanDitolak("inventaris berubah; buat preview baru")
    hasil_dir = Path(bundle_hasil)
    lama = _baca_receipt(hasil_dir) if hasil_dir.exists() else None
    target_sidik = hashlib.sha256(perintah.target_id.encode("ascii")).hexdigest()
    if lama is not None:
        cocok = (
            lama.get("operasi_id") == perintah.operasi_id
            and lama.get("target_sidik") == target_sidik
            and lama.get("inventaris_sidik") == perintah.inventaris_sidik
            and lama.get("backup_id") == perintah.backup_id
        )
        if not cocok:
            raise PenghapusanDitolak("operation ID dipakai untuk permintaan berbeda")
        return HasilPenghapusan(perintah.operasi_id, lama["status"],
                                str(hasil_dir / "bundle"), lama["pseudonim"],
                                lama["inventaris_sidik"], lama["backup_id"],
                                False, lama.get("sesi_dicabut", 0))
    if hasil_dir.exists():
        raise PenghapusanDitolak("tujuan bundle hasil tidak kosong")
    pseudonim = _pseudonim(perintah)
    hasil_dir.parent.mkdir(parents=True, exist_ok=True)
    with admin_service.kunci_operasi(path_admin, perintah.operasi_id):
        # Periksa lagi setelah lock: retry yang tadi belum melihat hasil tidak
        # boleh membuat staging kedua atau menganggap direktori sukses sebagai konflik.
        lama = _baca_receipt(hasil_dir) if hasil_dir.exists() else None
        if lama is not None:
            if (lama.get("operasi_id") != perintah.operasi_id
                    or lama.get("target_sidik") != target_sidik
                    or lama.get("inventaris_sidik") != perintah.inventaris_sidik
                    or lama.get("backup_id") != perintah.backup_id):
                raise PenghapusanDitolak("operation ID dipakai untuk permintaan berbeda")
            return HasilPenghapusan(
                perintah.operasi_id, lama["status"], str(hasil_dir / "bundle"),
                lama["pseudonim"], lama["inventaris_sidik"], lama["backup_id"],
                False, lama.get("sesi_dicabut", 0),
            )
        if hasil_dir.exists():
            raise PenghapusanDitolak("tujuan bundle hasil tidak kosong")
        with tempfile.TemporaryDirectory(prefix="jagomat-family-delete-", dir=str(hasil_dir.parent)) as tmp:
            tmp_path = Path(tmp)
            staging = tmp_path / "hasil"
            bundle_baru = staging / "bundle"
            bundle_baru.mkdir(parents=True, mode=0o700)
            paths = _copy_live({
                "belajar": path_belajar, "auth": path_auth,
                "admin": path_admin, "ai": path_ai,
                "pendamping": path_pendamping,
            }, bundle_baru)
            target = _target(paths["auth"], perintah.target_id)
            siswa_ids = _ubah_belajar(
                paths["belajar"], target["pengguna"], perintah.target_id, pseudonim, sekarang=sekarang)
            with database.buka(paths["belajar"]) as kon:
                sambungan_dicabut, ortu_dihapus = admin_ortu_layanan.dilepas_oleh(
                    kon, siswa_ids, OLEH_HAPUS_KELUARGA)
            _ubah_pendamping(paths["pendamping"], perintah.target_id)
            _ubah_ai(paths["ai"], target["pengguna"], pseudonim)
            _ubah_admin(paths["admin"], perintah.target_id)
            id_murid, intent_dihapus = _ubah_auth(paths["auth"], perintah, pseudonim, siswa_ids)
            _ubah_kontak_murid(paths["belajar"], id_murid)
            for id_ortu in ortu_dihapus:
                auth.hapus_akun_orang_tua(id_ortu, paths["auth"])
            registrasi_db_dihapus = _hapus_registrasi_anak(paths["belajar"], siswa_ids)
            for path in paths.values():
                if path.suffix == ".db":
                    with contextlib.closing(sqlite3.connect(path)) as kon:
                        mode = str(kon.execute("PRAGMA journal_mode=DELETE").fetchone()[0]).lower()
                        if mode != "delete":
                            raise PenghapusanDitolak("state hasil bukan mode DELETE")
                for akhiran in ("-wal", "-shm"):
                    samping = path.with_name(path.name + akhiran)
                    if samping.exists():
                        samping.unlink()
                lock = path.with_name("." + path.name + ".lock")
                if lock.exists():
                    lock.unlink()
            # Bundle sumber tetap pemulihan; hasil adalah kandidat baru yang
            # harus divalidasi/integrity-check sebelum cutover oleh operator.
            output_bundle_id = "hapus-" + perintah.operasi_id
            admin_backup.buat_manifest(
                bundle_baru, bundle_id=output_bundle_id, cutoff=sekarang)
            admin_backup.validasi_bundle(bundle_baru, bundle_id=output_bundle_id)
            sidik_ortu = [_sidik_akun(id_ortu) for id_ortu in ortu_dihapus]
            sesi_dicabut = _hitung_sesi(path_sesi, perintah.target_id, frozenset(sidik_ortu))
            receipt = {
                "versi": 1, "operasi_id": perintah.operasi_id,
                "actor_id": perintah.actor_id, "target_sidik": target_sidik,
                "inventaris_sidik": perintah.inventaris_sidik,
                "backup_id": perintah.backup_id, "pseudonim": pseudonim,
                "status": "succeeded", "dibuat": sekarang,
                "bundle_hasil_id": output_bundle_id,
                "sesi_dicabut": sesi_dicabut,
                "registrasi_anak_dihapus": {"intent": intent_dihapus,
                                            "baris_db": registrasi_db_dihapus},
                "akun_orang_tua": {"sambungan_dicabut": sambungan_dicabut, "dihapus_sidik": sidik_ortu},
                "matriks": list(MATRIS_RETENSI),
            }
            _receipt_path(staging).write_text(
                json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
            _receipt_path(staging).chmod(0o600)
            os.replace(str(staging), str(hasil_dir))
    return HasilPenghapusan(perintah.operasi_id, "succeeded",
                            str(hasil_dir / "bundle"), pseudonim,
                            perintah.inventaris_sidik, perintah.backup_id,
                            True, sesi_dicabut)
