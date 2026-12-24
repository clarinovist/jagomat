"""Panel Guru di form Setelah sesi (mockup 28 Nov): saran tugas dari Peta dan soal "Bahas di kelas" ke materi.

Dipanggil `guru_pertemuan_http` SESUDAH pertemuan terbukti milik guru dari sesi (`guru_pengganti.pertemuan_milik`);
anggota datang dari pertemuan itu. Hanya baca. Tidak menulis apa pun: materi hanya DIISIKAN di form (guru tetap
mengubah dan mengirim sendiri), dan saran tugas hanya mengelompokkan pilihan yang sudah sah (validasi server sama).

- Disarankan: topik tugas yang label awamnya ada di "perlu dilatih" Peta terbit anak, ditambah topik tugas terakhir
  dari guru ini (lanjutan). Peta blueprint memakai nama materi sendiri, jadi bisa tidak cocok: saran lalu hanya
  topik terakhir, atau kosong (tampilan sama dengan sebelumnya).
- Bahas di kelas: soal bertanda dibahas pada tugas pertemuan sebelumnya (paket yang sama) yang SUDAH selesai diperiksa
  guru ini, menjadi baris "Bahas soal N tugas pertemuan K". HANYA Private: materi Mini tampil ke semua orang tua
  kelompok, jadi tidak diisi. Maksimal `MAKS_MATERI` baris.
"""
from __future__ import annotations

import logging
from contextlib import closing
from typing import List, Sequence

_log = logging.getLogger(__name__)
MAKS_MATERI = 5


def _siswa(pertemuan: dict) -> List[int]:
    return sorted({int(a["siswa_id"]) for a in pertemuan["anggota"]})


def _id_awal(pertemuan: dict) -> str:
    return pertemuan["kunci"].split(":", 1)[0]


def disarankan(guru_id: str, pertemuan: dict, opsi: Sequence) -> List[str]:
    """Id topik (subset `opsi`) yang disarankan; [] bila tidak ada atau galat baca.

    Materi "perlu dilatih" di Peta dicocokkan ke topik lewat `kelompok_cocok.label_topik` menurut kelas tiap anak: cek
    20 soal menyimpan nama materi ("Data & diagram"), hasil cek lama menyimpan nama topik ("Statistika").
    """
    import guru_kelas
    import guru_murid_baca
    import guru_tugas_dasar
    import kelompok_cocok
    sah = [id_topik for id_topik, _label in opsi]
    siswa = sorted({int(a["siswa_id"]) for a in pertemuan["anggota"] if not a.get("arsip")})
    saran = set()
    try:
        kelas = guru_kelas.kelas_siswa(siswa)
        with closing(guru_murid_baca._belajar_ro()) as kon:
            for sid in siswa:
                peta = guru_murid_baca._peta(kon, sid)
                perlu = set(peta["urutan"]) if peta else set()
                saran.update(t for t in sah if perlu & kelompok_cocok.label_topik(t, kelas.get(sid)))
        for sid in siswa:
            milik = [t for t in guru_tugas_dasar.daftar_siswa(sid) if t["guru_akun"] == guru_id]
            if milik:
                saran.add(milik[0]["topik"])
    except Exception as galat:  # noqa: BLE001 - tanpa saran, pilihan lama tetap
        _log.warning("saran tugas tidak terbaca: %s", type(galat).__name__)
        return []
    return [t for t in sah if t in saran]


def materi_bahas(guru_id: str, pertemuan: dict, nama: dict) -> List[str]:
    """Baris materi dari soal "Bahas di kelas" tugas pertemuan sebelumnya; [] bila tidak ada atau galat baca."""
    import guru_murid_baca
    import guru_periksa_dasar
    import tugas_anak_baca
    ke_lalu = int(pertemuan["ke"]) - 1
    # Mini Class: materi dibagikan ke SEMUA orang tua kelompok, jadi soal salah per anak tidak boleh masuk ke sana.
    if ke_lalu < 1 or pertemuan["jenis"] == "kelompok":
        return []
    kelompok = False
    baris = []
    try:
        with closing(guru_murid_baca._belajar_ro()) as kon:
            for sid in _siswa(pertemuan):
                for t in tugas_anak_baca.tugas_anak(kon, sid):
                    if (t["guru_akun"] != guru_id or t.get("pertemuan_ke") != ke_lalu
                            or not tugas_anak_baca.milik_paket(t, _id_awal(pertemuan))
                            or not guru_periksa_dasar.sudah_selesai(t["sesi_id"])):
                        continue
                    nomor = sorted(n for n, v in guru_periksa_dasar.terkini(t["sesi_id"]).items() if v["bahas"])
                    for n in nomor:
                        akhir = " (%s)" % nama.get(sid, "Anak") if kelompok else ""
                        baris.append("Bahas soal %d tugas pertemuan %d%s" % (n, ke_lalu, akhir))
    except Exception as galat:  # noqa: BLE001 - materi kosong, form tetap tampil
        _log.warning("soal dibahas tidak terbaca: %s", type(galat).__name__)
        return []
    return baris[:MAKS_MATERI]
