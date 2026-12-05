"""Pemasang inti soal di titik masuk: pembaca sakelar dan topik di luar inti.

Inti soal (`topics`, `basic_numbers_versions`, dst.) tidak mengimpor modul di luar inti. Modul ini memasang
keduanya. Impor `pasang_inti` sekali di setiap titik masuk (server `serve.py`, setelan tes, skrip yang memakai
inti) sebelum inti dipakai.
"""
import feature_switch  # noqa: F401  (memasang pembaca sakelar ke sakelar_port saat dimuat)
import topics


def _muat_cek_blueprint() -> None:
    import topic_cek_blueprint  # noqa: F401  (mendaftarkan diri saat impor)


topics.pasang_pemuat_tambahan(_muat_cek_blueprint)
