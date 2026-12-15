"""Pembantu tes Paket Lomba: event, katalog, anak, dan status les SINTETIS di DB belajar sementara."""
from __future__ import annotations

import contest_assignment_store as AS
import contest_paket as PK
import database
import lomba_paket_beli as beli
import lomba_paket_katalog as katalog
import lomba_paket_les as les
import lomba_paket_putusan as putusan
import schema_lomba_paket as sk

EVENT = PK.PAKET_AKTIF.id
EVENT_B = "uji_lomba_b"
KINI = "2026-12-01T03:00:00"
BESOK = "2026-12-02T03:00:00"
HARI_H = "2026-12-20"
ADMIN = "admin_sintetis"
PENUH = les.StatusLes(sk.JENIS_PENUH)
UPGRADE = les.StatusLes(sk.JENIS_UPGRADE, "kor_" + "1" * 32, "akun_" + "9" * 32, 5)
MINI = les.StatusLes(les.TUNGGU_MINI)
TABEL = sk.TABEL + ("lomba_penugasan", "lomba_akses_manual")


def siapkan_event(kon, id_event=EVENT, *, tanggal=HARI_H, status="aktif", nama="Persiapan OSN-K"):
    """Event uji: seed Corexis disetel; event lain = salinan barisnya."""
    if kon.execute("SELECT 1 FROM lomba_event WHERE id=?", (id_event,)).fetchone() is None:
        asal = {**dict(kon.execute("SELECT * FROM lomba_event WHERE id=?", (EVENT,)).fetchone()), "id": id_event}
        kon.execute("INSERT INTO lomba_event(%s) VALUES(%s)" % (",".join(asal), ",".join("?" * len(asal))),
                    tuple(asal.values()))
    kon.execute("UPDATE lomba_event SET nama=?,tanggal=?,status=?,kelas_min=1,kelas_maks=6 WHERE id=?",
                (nama, tanggal, status, id_event))
    kon.commit()


def paket(kon, event=EVENT, nama="Persiapan 8x", pertemuan=8, harga=900_000, upgrade=250_000) -> int:
    nilai = {"event_id": event, "nama": nama, "pertemuan": pertemuan, "harga": harga, "harga_upgrade": upgrade,
             "status": "aktif", "revisi": 1, "diubah": KINI, "diubah_oleh": ADMIN}
    pid = kon.execute("INSERT INTO lombapaket_katalog(%s) VALUES(%s)" % (",".join(nilai), ",".join("?" * len(nilai))),
                      tuple(nilai.values())).lastrowid
    kon.commit()
    return pid


def anak(kon, nama="Anak Sintetis") -> int:
    siswa = database.tambah_siswa(kon, nama, "P3", pemilik="guru")
    kon.commit()
    return siswa


def tagih(kon, siswa, pid, status=PENUH, kini=KINI, kelas=4, kode=None) -> str:
    tawar = next(t for t in beli.penawaran(kon, siswa, kelas, status, kini) if any(p.id == pid for p in t.paket))
    return beli.buat_tagihan(kon, siswa, kelas, status, pid, tawar.sidik, kini,
                             acak=(lambda bebas: bebas[0]) if kode is None else (lambda _bebas: kode))


def unggah(kon, siswa, n=1, kini=KINI) -> int:
    beli.catat_bukti(kon, siswa, "image/png", 10, "%064x" % n, "%032x" % (n + siswa * 1000), kini)
    return kon.execute("SELECT MAX(id) FROM lombapaket_bukti").fetchone()[0]


def lunas(kon, siswa, pid, status=PENUH, kini=KINI, n=1) -> str:
    order_id = tagih(kon, siswa, pid, status, kini)
    putusan.setujui(kon, order_id, ADMIN, kini, bukti_dilihat=unggah(kon, siswa, n, kini))
    return order_id


def aktif(kon, siswa, event=EVENT) -> bool:
    baris = AS.ambil_event(kon, siswa, event)
    return baris is not None and bool(baris.aktif)


def isi_tabel(kon) -> dict:
    return {t: [tuple(b) for b in kon.execute("SELECT * FROM %s ORDER BY rowid" % t)] for t in TABEL}
