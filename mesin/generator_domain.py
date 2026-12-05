"""Kompatibilitas: domain sidik kini tinggal di `generator` (inti soal).

Batas inti soal melarang `generator` mengimpor modul ini. Pemakai di luar inti (kurikulum, tes) tetap bisa
mengimpor dari sini; isinya sama dengan yang ada di `generator`.
"""

from generator import DomainSidik, bersihkan_cache_domain, domain_sidik  # noqa: F401
