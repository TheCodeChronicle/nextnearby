import unittest
from zebulon_agendas import parse,collect,PAGE

F="https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/5888/Toz/x/"
HTML=f'''<a href="{F}12.07.2026-BoC-Agenda-Updated-Packet.pdf?disposition=inline">a</a>
<a href="/sites/default/files/uploads/agendas/01-15-2026-ws-agenda-packet-v2.pdf">b</a>
<a href="https://example.com/02.02.2026-agenda.pdf">other host</a>
<a href="{F.replace('5888','4336')}02.02.2026-agenda.pdf">other organization</a>
<a href="/files/13.40.2026-agenda.pdf">bad date</a>'''
ROBOTS="User-agent: *\nDisallow: /private/"

def server(page):
    def get(url):
        if url.endswith("robots.txt"):return ROBOTS
        if isinstance(page,Exception):raise page
        return page
    return get

class Zebulon(unittest.TestCase):
    def test_keeps_only_dated_town_pdfs(self):
        rows=parse(HTML)
        self.assertEqual([r["date"] for r in rows],["2026-12-07","2026-01-15"])
        self.assertFalse(any(r["meeting_confirmed"] for r in rows))
    def test_unrelated_and_unsafe_links(self):
        for path in ["12.01.2026-tax.pdf","12.01.2026-agenda.pdf?redirect=1","https://user@townofzebulon.org/12.01.2026-agenda.pdf","https://[invalid"]:
            self.assertEqual(parse(f'<a href="{path}">test</a>'),[])
    def test_failures_keep_earlier_rows(self):
        old=parse(HTML)
        for page,status in ((OSError(),"source_error"),("<p>nothing</p>","empty_source")):
            out=collect(old,server(page))
            self.assertEqual((out["status"],len(out["documents"])),(status,2))
    def test_robots_block_is_respected(self):
        def get(url):
            self.assertTrue(url.endswith("robots.txt"),"page must not be requested")
            return "User-agent: *\nDisallow: /"
        self.assertEqual(collect(get=get)["status"],"not_permitted")

if __name__=="__main__":unittest.main()
