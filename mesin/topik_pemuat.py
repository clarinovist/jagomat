"""Pemasang topik di luar inti soal: cek-blueprint.

Inti soal (`topics`) tidak mengimpor modul ini. Impor `topik_pemuat` sekali di titik masuk (server `serve.py`,
setelan tes) agar topik cek-blueprint ikut terdaftar sebelum paket topik dimuat.
"""
import topics


def _muat_cek_blueprint() -> None:
    import topic_cek_blueprint  # noqa: F401  (mendaftarkan diri saat impor)


topics.pasang_pemuat_tambahan(_muat_cek_blueprint)
