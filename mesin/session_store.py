"""Pembuatan sesi biasa, gabungan, urutan, dan remedial."""
from __future__ import annotations

import sqlite3
from typing import Any

from generator import LEVEL_BAWAAN
from templates import Soal
from topics import TOPIK_BAWAAN


def _simpan_butir_sesi(
    kon: sqlite3.Connection,
    sesi_id: int,
    nomor: int,
    soal: Soal,
    *,
    question_views_module,
    simpan_soal_func,
    serialisasi,
) -> int:
    """Simpan relasi soal beserta snapshot penyajiannya."""
    penyajian = question_views_module.penyajian_dari_soal(soal)
    soal_id = simpan_soal_func(kon, soal)
    cur = kon.execute(
        """INSERT INTO sesi_soal (
               sesi_id, soal_id, nomor,
               teks_soal, bagian_soal, tantangan_soal, minta_restatement,
               penyajian_json, penyajian_versi, renderer_versi, asal_teks,
               status_visual, mode_representasi, fingerprint_matematis,
               fingerprint_penyajian
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            sesi_id,
            soal_id,
            nomor,
            penyajian.teks_soal,
            penyajian.bagian_soal,
            int(penyajian.tantangan_soal),
            int(penyajian.minta_restatement),
            serialisasi(penyajian),
            penyajian.penyajian_versi,
            penyajian.renderer_versi,
            penyajian.asal_teks,
            penyajian.status_visual,
            penyajian.mode_representasi,
            penyajian.fingerprint_matematis,
            penyajian.fingerprint_penyajian,
        ),
    )
    butir_id = int(cur.lastrowid)
    import context_store
    context_store.simpan_butir(kon, sesi_id, butir_id, soal)
    return butir_id


# ── Sesi ────────────────────────────────────────────────────────────────


def buat_sesi(
    kon: sqlite3.Connection,
    siswa_id: int,
    seed: int,
    topik: str = TOPIK_BAWAAN,
    tanggal: str | None = None,
    level: str = LEVEL_BAWAAN,
    mode: str = "diagnostik",
    timer_mode: str = "tanpa",
    durasi_menit: int = 15,
    timer_auto: int = 0,
    jumlah_soal: int | None = None,
    format_jawaban: str = 'isian',
    *,
    pembuat_lembar,
    simpan_butir,
) -> int:
    """Bangkitkan lembar dari seed, simpan soalnya ke bank, rangkai jadi sesi."""
    from question_context import pastikan_materi_dibuka
    pastikan_materi_dibuka([topik])
    MODE_SAH = ("diagnostik", "drill")
    TIMER_SAH = ("tanpa", "sesi", "soal")
    if mode not in MODE_SAH:
        raise ValueError(f"mode tidak dikenal: {mode!r} (sah: {', '.join(MODE_SAH)})")
    if timer_mode not in TIMER_SAH:
        raise ValueError(
            f"timer_mode tidak dikenal: {timer_mode!r} (sah: {', '.join(TIMER_SAH)})"
        )
    if mode == "diagnostik":
        timer_mode, durasi_menit, timer_auto = "tanpa", 15, 0
    if not isinstance(durasi_menit, int) or not 1 <= durasi_menit <= 180:
        raise ValueError(f"durasi_menit tidak wajar: {durasi_menit!r}")

    from choice_store import validasi_format
    validasi_format(format_jawaban)
    from choice_generation import buat_lembar_pilihan
    pembuat = buat_lembar_pilihan if format_jawaban == 'pilihan_ganda' else pembuat_lembar
    lembar = pembuat(seed, level=level, topik=topik, jumlah_soal=jumlah_soal)
    # Level yang DICATAT adalah level yang benar-benar dipakai generator,
    # bukan yang diminta. `siswa.tingkat` teks bebas, dan `_level_efektif`
    # menormalkan nilai tak dikenal ke level paket — menyimpan yang mentah
    # membuat kolom ini berbohong: halaman murid menampilkan "level kelas 4"
    # untuk lembar yang isinya P3, dan laporan guru ikut salah label.
    # Level yang sah tidak tersentuh: untuk itu lembar.level == level.
    level = lembar.level

    kon.execute("SAVEPOINT buat_sesi_snapshot")
    try:
        if tanggal:
            cur = kon.execute(
                """INSERT INTO sesi (siswa_id, seed, topik, level, mode,
                                     timer_mode, durasi_menit, timer_auto, tanggal, format_jawaban)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (siswa_id, seed, topik, level, mode,
                 timer_mode, durasi_menit, timer_auto, tanggal, format_jawaban),
            )
        else:
            cur = kon.execute(
                """INSERT INTO sesi (siswa_id, seed, topik, level, mode,
                                     timer_mode, durasi_menit, timer_auto, format_jawaban)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (siswa_id, seed, topik, level, mode,
                 timer_mode, durasi_menit, timer_auto, format_jawaban),
            )
        sesi_id = int(cur.lastrowid)

        for nomor, soal in enumerate(lembar.soal, start=1):
            simpan_butir(kon, sesi_id, nomor, soal)
        if format_jawaban == 'pilihan_ganda':
            import choice_store
            choice_store.lengkapi_sesi(kon, siswa_id, sesi_id, lembar)
        kon.execute("RELEASE SAVEPOINT buat_sesi_snapshot")
        return sesi_id
    except Exception:
        kon.execute("ROLLBACK TO SAVEPOINT buat_sesi_snapshot")
        kon.execute("RELEASE SAVEPOINT buat_sesi_snapshot")
        raise


def buat_sesi_dari_urutan(
    kon: sqlite3.Connection,
    siswa_id: int,
    seed: int,
    urutan: tuple[str, ...],
    topik: str | Any = TOPIK_BAWAAN,
    level: str = LEVEL_BAWAAN,
    mode: str = "diagnostik",
    jenis: str = "biasa",
    sumber_sesi_id: int | None = None,
    *,
    soal_terpilih: tuple[Soal, ...] | None = None,
    pembuat_lembar,
    simpan_butir,
) -> int:
    """Sesi dengan komposisi soal DITENTUKAN pemanggil, bukan dari paket.

    Dipakai sesi gabungan (dan dulu remedial, sudah dihapus 3 Des 2026): template
    ditentukan pemanggil, bukan dari komposisi bawaan level. Sengaja fungsi terpisah, bukan parameter
    tambahan di buat_sesi — pemanggil biasa tidak boleh bisa menyetel
    komposisi tanpa sadar, dan alur normalnya tetap satu jalur.

    `topik` boleh objek Topik (paket ad-hoc lintas topik): yang tersimpan
    ke kolom `sesi.topik` adalah id-nya, supaya `topics.dari_sesi` bisa
    merekonstruksi paket yang sama saat lembar dicetak ulang.
    """
    from question_context import pastikan_materi_dibuka
    from topics import pemilik_template
    pastikan_materi_dibuka([pemilik_template(tid) for tid in urutan])
    if jenis not in ("biasa", "remedial"):
        raise ValueError(f"jenis sesi tidak dikenal: {jenis!r}")
    if jenis == "biasa" and sumber_sesi_id is not None:
        raise ValueError("sesi biasa tidak boleh memiliki sumber remedial")
    if soal_terpilih is None:
        lembar = pembuat_lembar(seed, urutan=urutan, level=level, topik=topik)
    else:
        from collections import Counter
        from generator import Lembar

        if (Counter(s.template_id for s in soal_terpilih) != Counter(urutan)
                or any(s.level != level for s in soal_terpilih)):
            raise ValueError("soal terpilih tidak cocok dengan komposisi atau level")
        lembar = Lembar(seed, soal_terpilih, level)
    topik_id = getattr(topik, "id", topik)
    kon.execute("SAVEPOINT buat_sesi_urutan_snapshot")
    try:
        cur = kon.execute(
            """INSERT INTO sesi (siswa_id, seed, topik, level, mode,
                                 timer_mode, durasi_menit, timer_auto,
                                 jenis, sumber_sesi_id)
               VALUES (?, ?, ?, ?, ?, 'tanpa', 15, 0, ?, ?)""",
            (siswa_id, seed, topik_id, lembar.level, mode, jenis, sumber_sesi_id),
        )
        sesi_id = int(cur.lastrowid)
        for nomor, soal in enumerate(lembar.soal, start=1):
            simpan_butir(kon, sesi_id, nomor, soal)
        kon.execute("RELEASE SAVEPOINT buat_sesi_urutan_snapshot")
        return sesi_id
    except Exception:
        kon.execute("ROLLBACK TO SAVEPOINT buat_sesi_urutan_snapshot")
        kon.execute("RELEASE SAVEPOINT buat_sesi_urutan_snapshot")
        raise


def buat_sesi_gabungan(
    kon: sqlite3.Connection,
    siswa_id: int,
    seed: int,
    topik_ids: list[str],
    level: str = LEVEL_BAWAAN,
    mode: str = "diagnostik",
    jumlah_soal: int | None = None,
    format_jawaban: str = 'isian',
    *,
    pembuat_lembar,
    simpan_butir,
    pilih_level,
) -> int:
    """Sesi lintas BEBERAPA topik pilihan guru (poin 4 tahap 2).

    Kolom `sesi.topik` menyimpan id gabungan ("gabungan:a,b") sehingga
    sesi lama tetap bisa dibaca: `topics.dari_sesi` mengurainya kembali.
    Soalnya sendiri sudah tersimpan baris-per-baris di tabel soal, jadi
    replay tidak bergantung pada paket ad-hoc ini. Default diagnostik dijaga
    untuk pemanggil internal lama; form gabungan mengirim mode secara eksplisit.
    """
    if mode not in ("diagnostik", "drill"):
        raise ValueError(f"mode tidak dikenal: {mode!r}")

    from topics import gabungan
    from question_context import pastikan_materi_dibuka

    pastikan_materi_dibuka(topik_ids)
    paket = gabungan(topik_ids)
    # Level datang dari `siswa.tingkat` (teks bebas), bukan dari pilihan
    # guru — dan tidak semua topik punya semua level (logika melompati P4,
    # kombinatorik mulai P5). Anak P4 yang memilih dua topik tanpa P4 dulu
    # membuat generator melempar ValueError dan handler mati. Level yang
    # bukan pilihan pengguna dinormalkan, bukan ditolak.
    if level not in paket.komposisi:
        level = pilih_level(level, paket.komposisi)
    from choice_store import validasi_format
    from choice_generation import buat_lembar_pilihan
    validasi_format(format_jawaban)
    pembuat = buat_lembar_pilihan if format_jawaban == 'pilihan_ganda' else pembuat_lembar
    lembar = pembuat(seed, level=level, topik=paket, jumlah_soal=jumlah_soal)
    kon.execute("SAVEPOINT buat_sesi_gabungan_snapshot")
    try:
        cur = kon.execute(
            """INSERT INTO sesi (siswa_id, seed, topik, level, mode,
                                 timer_mode, durasi_menit, timer_auto, format_jawaban)
               VALUES (?, ?, ?, ?, ?, 'tanpa', 15, 0, ?)""",
            (siswa_id, seed, paket.id, lembar.level, mode, format_jawaban),
        )
        sesi_id = int(cur.lastrowid)
        for nomor, soal in enumerate(lembar.soal, start=1):
            simpan_butir(kon, sesi_id, nomor, soal)
        if format_jawaban == 'pilihan_ganda':
            import choice_store
            choice_store.lengkapi_sesi(kon, siswa_id, sesi_id, lembar)
        kon.execute("RELEASE SAVEPOINT buat_sesi_gabungan_snapshot")
        return sesi_id
    except Exception:
        kon.execute("ROLLBACK TO SAVEPOINT buat_sesi_gabungan_snapshot")
        kon.execute("RELEASE SAVEPOINT buat_sesi_gabungan_snapshot")
        raise


def _level_terdekat(level: str, tersedia) -> str:
    """Level didukung yang PALING DEKAT dengan level anak.

    Dipakai sesi gabungan: paket sasaran bisa saja tidak punya level anak
    (logika melompati P4). Memilih yang terdekat — bukan yang pertama —
    menjaga soal tetap sepadan: anak P4 dapat P3, bukan P6.
    Seri (mis. P4 antara P3 dan P5) diputus ke bawah: lebih baik sedikit
    terlalu mudah daripada terlalu sulit untuk latihan ulang.
    """
    from templates import LEVEL, LEVEL_BAWAAN

    urut = [lv for lv in LEVEL if lv in tersedia]
    if not urut:
        return level
    if level not in LEVEL:
        level = LEVEL_BAWAAN
    posisi = LEVEL.index(level)
    return min(urut, key=lambda lv: (abs(LEVEL.index(lv) - posisi),
                                     LEVEL.index(lv)))
