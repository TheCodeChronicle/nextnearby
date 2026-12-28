import unittest
from coverage_audit import audit, preserve
from pdflist import listings
from business_evidence import opening_label


class CoverageTests(unittest.TestCase):
    def test_quality_indicators_complete(self):
        from coverage_audit import quality_indicators
        from datetime import date
        q = quality_indicators(records=10, missing_links=2, conflicts=1,
            mapped=8, coordinate_conflicts=1, source_states=["available", "source_error"],
            last_success="2026-12-20", groups={"business": 3, "homes": 4, "other": 3},
            as_of=date(2026, 12, 27))
        self.assertEqual(q["indicators"], dict(source_health=50, freshness=100,
            source_links=80, timeline_consistency=90, category_representation=100,
            map_coverage=70))
        self.assertEqual(q["measured_weight"], 100)
        self.assertEqual(q["score"], 79)

    def test_quality_indicators_unknown(self):
        from coverage_audit import quality_indicators
        from datetime import date
        q = quality_indicators(records=0, missing_links=0, conflicts=0,
            mapped=0, coordinate_conflicts=0, source_states=["unknown"],
            last_success="—", groups={}, as_of=date(2026, 12, 27))
        self.assertIsNone(q["score"])
        self.assertEqual(q["measured_weight"], 0)
        self.assertTrue(all(v is None for v in q["indicators"].values()))

    def test_quality_indicators_freshness_and_bounds(self):
        from coverage_audit import quality_indicators
        from datetime import date
        for stamp, expected in [("2026-12-19", 75), ("2026-11-26", 40),
                                ("2026-09-27", 0), ("2026-12-28", None),
                                ("bad", None)]:
            q = quality_indicators(records=1, missing_links=2, conflicts=2,
                mapped=0, coordinate_conflicts=1, source_states=["available"],
                last_success=stamp, groups={"business": 1}, as_of=date(2026, 12, 27))
            self.assertEqual(q["indicators"]["freshness"], expected)
            self.assertEqual(q["indicators"]["source_links"], 0)
            self.assertEqual(q["indicators"]["map_coverage"], 0)
            if expected is None:
                self.assertIsNone(q["score"])

    def test_dated_pdf(self):
        page = """<a href='Agenda010826.pdf?t=2026'><a href="2024-07-22%20BPB%20Agenda.pdf">
        <a href="Agenda023126.pdf"><a href="Minutes010826.pdf">"""
        rows = listings(page, "https://example.org")
        self.assertEqual([x["meeting_date"] for x in rows], ["2026-01-08","2024-07-22"])

    def test_manual(self):
        old = {"a": {"manual_review":True,"status":"Delayed"}}
        new = {"a": {"status":"Approved"}}
        self.assertEqual(preserve(old,new)[0]["incoming"]["status"], "Approved")
        self.assertEqual(new, old)
        self.assertIn("not independently",opening_label({"status":"Open"}))

    def test_shared_places(self):
        rows = audit()
        self.assertEqual(sum(r[0]=="Hillsborough" for r in rows),1)
        self.assertTrue(any(r[0]=="Mebane" for r in rows))

    def test_archives(self):
        self.assertEqual(listings('<a href="Agenda/11-23-26.pdf">Agenda</a>', "https://www.broadwaync.com")[0]["meeting_date"],"2026-11-23")
        from pdflist import harnett_packets
        page = '<a href="DocView.aspx?dbid=0&amp;id=6687735&amp;repo=HarnettCounty">December 15, 2026 Regular Meeting</a>'
        self.assertEqual(harnett_packets(page, "Board")[0]["meeting_date"],"2026-12-15")
        self.assertFalse(harnett_packets(page.replace("DocView", "https://example.com/DocView"), "Board"))

    def test_history(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from datetime import date
        from coverage_audit import archive_missing, read
        with TemporaryDirectory() as tmp:
            archive_missing(Path(tmp), {"a":{"status":"Proposed"}}, {}, date.today())
            self.assertEqual(read(Path(tmp)/"project-archive.json")["a"][0]["project"]["status"],"Proposed")

    def test_spaces(self):
        row = listings('<a href="Agendas and Minutes/Agenda010826.pdf">','https://www.coatsnc.org')[0]
        self.assertIn('Agendas%20and%20Minutes',row['url'])

    def test_separate_amendment_and_duplicate(self):
        import public_api
        from datetime import date
        old = dict(name="Campbell Creek", source_id="SMS-169", source_adapter="lee_api",status="approved")
        amendment = dict(old, source_id="SPB-2025-0102",status="proposed")
        rows,_=public_api.merge_preserving({},[old,amendment,old],date.today())
        self.assertEqual(len(rows),2)
        refreshed,_=public_api.merge_preserving(rows,[amendment,old],date.today())
        self.assertEqual(rows,refreshed)

    def test_expanded_lee(self):
        import public_api
        from datetime import date
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.LEE_FIELDS.split(",")]}
            return {"features":[{"attributes":dict(OBJECTID=1,Name="Example",Project_Nu="MF-21",
                Type="Multi-family Development",Status="Under Review",Jurisdicti="City of Sanford")} ]}
        row,=public_api.fetch_lee("sanford",fetch,checked=date.today())
        self.assertEqual((row["group"],row["status"]),("homes","under review"))
        self.assertFalse(public_api.fetch_lee("broadway",fetch,checked=date.today()))

    def test_mebane_mixed(self):
        import mebane
        from datetime import date
        rows=[dict(attributes=dict(OBJECTID=i,Name="Two uses",Category=kind,CaseNumber="R-15",Statue=stage))
              for i,kind,stage in [(1,"New Commercial","Under Construction"),(2,"New Residential","Preliminary Plan Approved")]]
        row,=mebane.projects(date.today(),lambda *_:{"features":rows})
        self.assertEqual(row["status"],"Multiple stages")
        self.assertEqual(row["group"],"other")
        with self.assertRaises(ValueError):
            mebane.projects(date.today(),lambda *_:{"features":rows,"exceededTransferLimit":True})

    def test_source_points_and_centroids(self):
        from public_api import map_location
        self.assertEqual(map_location({"geometry":{"x":-78.7,"y":35.6}})["lat"],35.6)
        self.assertEqual(map_location({"centroid":{"x":-79.2,"y":35.5}})["lon"],-79.2)
        for pt in [(0,0),(35,-78),(100000,200000), (float("nan"),35.7),(-78,None)]:
            self.assertEqual(map_location({"geometry":dict(zip(["x","y"],pt))}),{})

    def test_conflicting_points(self):
        from public_api import merge_preserving
        from datetime import date
        project = dict(name="Two parcels",source_adapter="morrisville_api",source_id="same",status="approved",lat=35.82,lon=-78.82)
        merged,_ = merge_preserving({},[project,dict(project,lat=35.83),project],date.today())
        self.assertEqual(len(merged),1)
        self.assertNotIn("lat",merged["two parcels"])
        self.assertTrue(merged["two parcels"]["coordinate_conflict"])
        with self.assertRaises(ValueError):
            merge_preserving({},[project,dict(project,status="proposed")],date.today())

    def test_carrboro_exact_match(self):
        from carrboromap import parcel_points
        features = [{"attributes":{"OBJECTID":1,"PIN_1":"1234567890, 9876543210"}}]
        rows = [{"attributes":{"parno":s,"cntyname":"Orange"},"geometry":{"x":-79.07,"y":35.91}}
                for s in ("1234567890","9876543210")]
        def get(url):
            return {"features":rows,"spatialReference":{"wkid":4326}}
        self.assertEqual(parcel_points(features,get),{1:(35.91,-79.07)})
        rows.append(rows[0])
        self.assertFalse(parcel_points(features,get))
        del rows[1:]
        self.assertFalse(parcel_points(features,get))

    def test_dunn_documents(self):
        from pdflist import dunn_documents
        links = ['http://www.cityofdunn.org/downloads/agenda-06-9-26-ws.pdf',
                 '/downloads/agenda-9-22-26-regular.doc',
                 '/downloads/agenda-2-30-2026.doc',
                 'https://example.org/downloads/agenda-7-31-26.doc']
        rows=dunn_documents(''.join('<a href="'+u+'">' for u in links),'Council')
        self.assertEqual([r["meeting_date"] for r in rows],['2026-06-09','2026-09-22'])
        self.assertEqual([r['metadata_only'] for r in rows],[False,True])

    def test_coats_document_year(self):
        link='<a href="/2062.10.29_TOC_BOC_Special%20Meeting_Agenda.pdf?t=1">'
        row,=listings(link,"https://www.coatsnc.org")
        self.assertEqual(row["meeting_date"],"2026-10-29")
        self.assertIn("2062",row["url"])

    def test_source_links_and_reporting(self):
        import render
        from datetime import date
        from source_records import link
        from urllib.parse import parse_qs,urlsplit
        p=dict(key="case:B2500014",number="B2500014",id=21294,name="Example",status="Approved",type="Homes",description="",dates={"approved":"2026-01-01","proposed":"2026-02-01"})
        q=parse_qs(urlsplit(link("Durham",p)).query)
        self.assertEqual(q["where"],["A_NUMBER='B2500014'"])
        self.assertFalse(link("Durham",dict(p,link="https://example.org")))
        self.assertFalse(link("Durham County",p))
        card=render.dev_card(p,date.today())
        self.assertIn("out of sequence",card)
        self.assertNotIn('class="stages"',card)
        rows=[dict(p,dates={},status=t) for t in ("Denied","Proposed","Under review","Open","Delayed")]
        page=render.dev_section("x","Housing","",rows,date.today())
        for row in rows:
            self.assertIn(row["status"]+" (1)",page)

    def test_rss_listing_survives_failed_packet_then_recovers(self):
        import civicplusrss, scrape
        from datetime import date
        feed = "".join(f"<item><title>{title} City Council Meeting</title><link>https://example.org/PreviousVersions/{i}</link></item>" for i,title in enumerate(["February 31, 2026","October 5, 2026"]))
        rows=civicplusrss.listings(feed,"https://example.org",["city council"])
        self.assertEqual([r["meeting_date"] for r in rows],["2026-10-05"])
        state={"agendas":{}}
        scrape.update(state,rows,date.today(),lambda _:b"",lambda _:"")
        self.assertTrue(state["agendas"]["rss1"]["metadata_only"])
        self.assertEqual(state["agenda_errors"],1)
        scrape.update(state,rows,date.today(),lambda _:b"Agenda",lambda _:"Agenda")
        self.assertNotIn("metadata_only",state["agendas"]["rss1"])

    def test_legacy_sources(self):
        from source_records import public_url
        row=dict(id=245,key="pid:245",link="http://www.townofchapelhill.org/home")
        self.assertIn("ProjectID%3D245", public_url("Chapel Hill",row))
        self.assertIsNone(public_url("Other",dict(row,link="javascript:bad")))
        direct="https://example.org/project"
        self.assertEqual(public_url("Other",dict(row,link=direct)),direct)

    def test_directory_sites_do_not_inflate_project_coverage(self):
        from publish_map import collect, ROOT
        from coverage_audit import candidate_review
        from research_queue import build
        published = collect(ROOT)
        ledger = audit()
        self.assertEqual(sum(row[13] for row in ledger), len(published["records"]))
        self.assertEqual(sum(row[14] for row in ledger), published["missing_or_invalid_coordinates"])
        self.assertEqual(len(candidate_review()),build(ROOT)["record_count"])
