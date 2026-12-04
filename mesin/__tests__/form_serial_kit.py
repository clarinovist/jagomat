"""Serialisasi form ala browser untuk uji "payload lama = payload baru".

Meniru yang dikirim browser saat form dikirim tanpa interaksi:
radio/checkbox hanya yang checked; select = opsi selected atau opsi pertama;
elemen disabled dilewati; input lain (termasuk hidden) mengirim value.
Tombol submit tidak dihitung. Dipakai saat <select> diganti pil/kartu radio.
"""

from __future__ import annotations

from html.parser import HTMLParser


class _Pengurai(HTMLParser):
    def __init__(self, form_id=None):
        super().__init__(convert_charrefs=True)
        self.form_id = form_id
        self.hasil = []
        self._select = None
        self._opsi = None
        self._teks_area = None

    def _ikut(self, a):
        if "disabled" in a or not a.get("name"):
            return False
        return self.form_id is None or a.get("form", self.form_id) == self.form_id

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input":
            jenis = (a.get("type") or "text").lower()
            if jenis in ("submit", "button", "reset", "image", "file"):
                return
            if not self._ikut(a):
                return
            if jenis in ("radio", "checkbox"):
                if "checked" in a:
                    self.hasil.append((a["name"], a.get("value", "on")))
                return
            self.hasil.append((a["name"], a.get("value", "")))
        elif tag == "select":
            self._select = a if self._ikut(a) else None
            self._opsi = []
        elif tag == "option" and self._opsi is not None:
            self._opsi.append([a.get("value"), "selected" in a, "", "disabled" in a])
        elif tag == "textarea" and self._ikut(a):
            self._teks_area = [a["name"], ""]

    def handle_data(self, data):
        if self._opsi:
            self._opsi[-1][2] += data
        if self._teks_area is not None:
            self._teks_area[1] += data

    def handle_endtag(self, tag):
        if tag == "select" and self._opsi is not None:
            if self._select is not None and self._opsi:
                # Opsi selected terakhir menang; bila tak ada, browser memilih
                # opsi pertama yang tidak disabled. Opsi disabled tidak dikirim.
                terpilih = [o for o in self._opsi if o[1]]
                pilih = terpilih[-1] if terpilih else next(
                    (o for o in self._opsi if not o[3]), None)
                if pilih is not None and not pilih[3]:
                    nilai = pilih[0] if pilih[0] is not None else pilih[2].strip()
                    self.hasil.append((self._select["name"], nilai))
            self._select = None
            self._opsi = None
        elif tag == "textarea" and self._teks_area is not None:
            self.hasil.append(tuple(self._teks_area))
            self._teks_area = None


def serialisasi_form(html: str, form_id: str | None = None) -> list:
    """Daftar (nama, nilai) urut dokumen. form_id: hanya kontrol dengan
    atribut form= itu (kontrol tanpa atribut form ikut dihitung)."""
    p = _Pengurai(form_id)
    p.feed(html)
    p.close()
    return p.hasil


def nama_kontrol(html: str) -> set:
    """Semua nama field (termasuk radio tak terpilih) untuk uji kontrak nama."""
    nama = set()

    class _N(HTMLParser):
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag in ("input", "select", "textarea") and a.get("name"):
                nama.add(a["name"])

    _N().feed(html)
    return nama
