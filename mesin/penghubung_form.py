"""Penghubung kontrol fragmen ke form host (dipindah dari `assistant_components` saat modul Pendamping dihapus, 3 Des 2026).

Murni teks HTML, tanpa DB/provider. Dipakai host halaman sesi dan profil anak bila fragmen samping diberikan.
"""

from __future__ import annotations

import html
from html.parser import HTMLParser


def _esc(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def hubungkan_form(markup: str, form_id: str, *, identitas_di_host: bool = False) -> str:
    """Hubungkan kontrol fragmen native yang dipindah ke kolom samping.

    Form mandiri milik fragmen tetap utuh. Kontrol tanpa form induk memakai
    form pekerjaan asal, sehingga draf ikut fallback POST tanpa nested form.
    """
    class Penghubung(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.hasil = []
            self.dalam_form = 0

        def handle_starttag(self, tag, attrs):
            teks = self.get_starttag_text()
            if (identitas_di_host and not self.dalam_form and tag == 'input'
                    and dict(attrs).get('name') in {'inline_host', 'inline_host_id', 'inline_posisi', 'inline_nomor'}):
                return
            if tag == 'form':
                self.dalam_form += 1
            if (not self.dalam_form and tag in {'input', 'button', 'select', 'textarea'}
                    and 'form' not in dict(attrs)):
                teks = teks[:-1] + f' form="{_esc(form_id)}">'
            self.hasil.append(teks)

        def handle_endtag(self, tag):
            if tag == 'form':
                self.dalam_form -= 1
            self.hasil.append(f'</{tag}>')

        def handle_data(self, data):
            self.hasil.append(data)

        def handle_entityref(self, name):
            self.hasil.append(f'&{name};')

        def handle_charref(self, name):
            self.hasil.append(f'&#{name};')

        def handle_comment(self, data):
            self.hasil.append(f'<!--{data}-->')

    parser = Penghubung()
    parser.feed(markup)
    parser.close()
    return ''.join(parser.hasil)
