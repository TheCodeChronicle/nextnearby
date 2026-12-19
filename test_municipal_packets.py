import json
from datetime import date
from pathlib import Path
import unittest

from municipal_packets import dated_links, wilsons_mills
from municipal_directory import roster

ROOT = Path(__file__).parent
DAY = date(2026,12,19)


class MunicipalIndexes(unittest.TestCase):
    def test_wilsons_mills_documents(self):
        base = 'https://www.wilsonsmillsnc.org'
        row = """<tr><td>Town Council Meeting</td><td><time datetime="2026-12-10"></time></td>
        <td><a href="/sites/default/files/uploads/agendas/one.pdf">Agenda</a></td>
        <td><a href="/sites/default/files/uploads/minutes/one.pdf">Minutes</a></td>
        <td><a href="/sites/default/files/uploads/other-agenda-files/packet.pdf">Packet</a></td></tr>"""
        agendas, minutes = wilsons_mills(row*2,base,DAY)
        self.assertEqual((len(agendas),len(minutes)),(1,1))
        self.assertTrue(agendas[0]["url"].endswith("packet.pdf"))
        self.assertTrue(agendas[0]["metadata_only"])
        self.assertEqual(minutes[0]["date"],"2026-12-10")
        for bad in (row.replace("Meeting","Meeting CANCELED"),row.replace("12-10","02-30"),
                    row.replace("/sites/","https://example.org/sites/")):
            self.assertEqual(wilsons_mills(bad,base,DAY),([],[]))

    def test_micro_nested_anchors(self):
        page = """<h3>2026 Minutes</h3><h3><a href="/_files/ugd/m.pdf">July 14 2026</a></h3>
        <h3>2026 Agendas</h3><h3><a href="/_files/ugd/a.pdf"><span>July&nbsp;14, 2026</span></a></h3>
        <h3><a href="/_files/ugd/b.pdf">July 14, 2025</a></h3>"""
        agendas, minutes = dated_links(page,"https://www.townofmicro.net","micro",DAY)
        self.assertEqual([a["url"].split("/")[-1] for a in agendas],["a.pdf"])
        self.assertEqual([m["url"].split("/")[-1] for m in minutes],["m.pdf"])

    def test_pine_level_minutes(self):
        link = '<a href="http://pinelevel.org/wp-content/uploads/file.pdf">May 4, 2026-SCM</a>'
        agendas, minutes = dated_links(link*2+link.replace('2026','2027'),"https://pinelevel.org","pine-level",DAY)
        self.assertFalse(agendas)
        self.assertEqual(len(minutes),1)
        self.assertTrue(minutes[0]['url'].startswith("https://pinelevel.org/"))
        self.assertIn("Special",minutes[0]["label"])

    def test_county_project_pages(self):
        towns = {json.loads(p.read_text())["name"]:p.stem for p in (ROOT/"towns").glob("*.json")}
        for name,_,_,parts in roster()["municipalities"].values():
            if set(parts) & {"Johnston","Chatham","Hoke"}:
                self.assertIn(name,towns)
                path = ROOT/"data"/towns[name]/"projects.json"
                self.assertTrue(json.loads(path.read_text()),name)

    def test_addressnc_watches_geometry_and_jurisdiction(self):
        import addressnc
        point = {"1":dict(slug="town",key="mall",address="107 NORTH MAIN STREET",municipality="TOWN",coordinates=[35,-79])}
        row = dict(attributes=dict(objectid=1,st_address="107 NORTH MAIN STREET",inc_muni="TOWN"),geometry=dict(x=-79,y=35))
        self.assertEqual(addressnc.review(point,[row]),[])
        self.assertEqual(addressnc.review(point,[]),["town/mall"])
        row["geometry"]["x"]=-78
        self.assertEqual(addressnc.review(point,[row]),["town/mall"])
        row["geometry"]["x"]=-79
        row["attributes"]["st_address"]="107 SOUTH MAIN STREET"
        self.assertEqual(addressnc.review(point,[row]),["town/mall"])
        self.assertEqual(point["1"]["coordinates"],[35,-79])

    def test_addressnc_pins_match_published_records(self):
        businesses = json.loads((ROOT/"independent_businesses.json").read_text())
        for oid,p in json.loads((ROOT/"addressnc.json").read_text()).items():
            r = json.loads((ROOT/"data"/p["slug"]/"projects.json").read_text())[p["key"]]
            b = next((item for item in businesses if item.get("project_key")==p["key"] and item["town"].upper()==p["municipality"]),None)
            self.assertEqual(p["coordinates"],b["coordinates"] if b else [r["lat"],r["lon"]])
            self.assertIn(oid,(b or r)["coordinate_source"])
