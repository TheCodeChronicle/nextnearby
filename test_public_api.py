import unittest
from datetime import date
import public_api

class PublicApiTests(unittest.TestCase):
    def test_commercial_filter_and_status(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.FIELDS.split(",")]}
            return {"features":[{"attributes":{"OBJECTID":1,"PROJ_NAME":"Example grocery","PROJ_DES":"Retail","STATUS":"Approved"}},{"attributes":{"OBJECTID":2,"PROJ_NAME":"Example homes","PROJ_DES":"Residential subdivision","STATUS":"Approved"}}]}
        rows=public_api.fetch_projects(fetch)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["status"],"approved")
    def test_preserve_curated(self):
        prev={"example grocery":{"name":"Example grocery","status":"approved"}}
        current=[{"name":"Example grocery","status":"completed"}]
        merged,_=public_api.merge_preserving(prev,current,date(2026,12,15))
        self.assertEqual(merged,prev)
    def test_failed_schema(self):
        with self.assertRaises(RuntimeError):
            public_api.fetch_projects(lambda url: {})

    def test_lee_jurisdiction_and_commercial_filter(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.LEE_FIELDS.split(",")]}
            return {"features":[{"attributes":{"OBJECTID":1,"Name":"Example retail","Type":"Commercial","Status":"Approved","Jurisdicti":"City of Sanford"}},{"attributes":{"OBJECTID":2,"Name":"Example office","Type":"Commercial","Status":"Approved","Jurisdicti":"Broadway"}},{"attributes":{"OBJECTID":3,"Name":"Example homes","Type":"Residential","Status":"Approved","Jurisdicti":"Sanford"}}]}
        self.assertEqual([p["name"] for p in public_api.fetch_lee("sanford",fetch)],["Example retail"])
        counts = {}
        self.assertEqual([p["name"] for p in public_api.fetch_lee("broadway",fetch,diagnostics=counts)],["Example office"])
        self.assertEqual(counts, {"rows_received":3,"other_jurisdiction":2,"accepted":1})
        self.assertEqual(public_api.fetch_lee("lee-county",fetch),[])

    def test_raleigh_permit_dedup_and_no_construction_inference(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.RALEIGH_FIELDS.split(",")]}
            return {"features":[{"attributes":{"OBJECTID":1,"permitnum":"TEST-1","projectname":"Example grocery","permitclassmapped":"Non-Residential","workclassmapped":"New Building","issueddate":1797206400000}},{"attributes":{"OBJECTID":2,"permitnum":"TEST-2","projectname":"Example homes","permitclassmapped":"Residential","workclassmapped":"New Building"}}]}
        rows=public_api.fetch_raleigh_permits(date(2026,12,15),fetch)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["status"],"approved")
        self.assertIsNone(rows[0]["dates"]["construction_start"])

    def test_wake_district_and_permit_only(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.WAKE_FIELDS.split(",")]}
            return {"features":[{"attributes":{"OBJECTID":1,"PERMIT_NUMBER":"TEST-1","DISTRICT":"Knightdale","PERMIT_TYPE":"Commercial Building","WORK_CLASS":"New Building or Addition","PROPOSED_USE":"Retail"}},{"attributes":{"OBJECTID":2,"PERMIT_NUMBER":"TEST-2","DISTRICT":"Wendell","PERMIT_TYPE":"Commercial Building","WORK_CLASS":"New Building or Addition","PROPOSED_USE":"Retail"}}]}
        rows=public_api.fetch_wake_permits("knightdale",date(2026,12,15),fetch)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["group"],"other")
        self.assertEqual(rows[0]["status"],"proposed")

    def test_wake_district_spelling_and_missing_inventory(self):
        from urllib.parse import parse_qs, urlsplit
        seen = []
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.WAKE_FIELDS.split(",")]}
            q = parse_qs(urlsplit(url).query)
            if q.get("returnDistinctValues") == ["true"]:
                return {"features":[{"attributes":{"DISTRICT":"Fuquay-Varina"}},{"attributes":{"DISTRICT":"Fuquay Varina ETJ"}}]}
            seen.append(q["where"][0])
            return {"features":[{"attributes":{"OBJECTID":1,"DISTRICT":"Fuquay-Varina","PERMIT_NUMBER":"TEST-FV","PERMIT_TYPE":"Commercial Building","WORK_CLASS":"New Building","PROPOSED_USE":"Retail"}},{"attributes":{"OBJECTID":2,"DISTRICT":"Fuquay Varina ETJ","PERMIT_NUMBER":"TEST-ETJ","PERMIT_TYPE":"Commercial Building","WORK_CLASS":"New Building","PROPOSED_USE":"Retail"}}]}
        counts = {}
        rows=public_api.fetch_wake_permits("fuquay-varina",date(2026,12,20),fetch,diagnostics=counts)
        self.assertEqual(counts, {"rows_received":2,"district_or_permit_type_mismatch":1,"accepted":1})
        self.assertEqual([r["number"] for r in rows],["TEST-FV"])
        self.assertIn("2025-12-20",seen[0])
        with self.assertRaises(RuntimeError):
            public_api.fetch_wake_permits("wendell",date(2026,12,20),fetch)

    def test_cary_plan_area_and_key(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.CARY_FIELDS.split(",")]}
            return {"features":[{"attributes":{"OBJECTID":1,"ApplicationName":"Example retail","ApplicationNumber":"26-DP-123","Status":"Approved","CommercialSqFt":5000}},{"attributes":{"OBJECTID":2,"ApplicationName":"Example homes","ApplicationNumber":"26-DP-124","Status":"Approved","UseGroup":"Residential"}}]}
        rows=public_api.fetch_cary_plans(date(2026,12,15),fetch)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["key"],"an:26-dp-123")
        self.assertEqual(rows[0]["non_res_sq_ft"],5000)

    def test_harnett_county_leads_not_municipal_businesses(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.HARNETT_FIELDS.split(",")]}
            if "returnIdsOnly" in url:
                return {"objectIds":[1,2]}
            return {"features":[{"attributes":{"OBJECTID":1,"PERMIT_NO":"TEST-1","PermitType":"BUILDING COMMERCIAL","PermitSubType":"MERCANTILE OR RETAIL SALES","City":"Coats"}},{"attributes":{"OBJECTID":2,"PERMIT_NO":"TEST-2","PermitType":"BUILDING COMMERCIAL","PermitSubType":"DEMOLITION"}}]}
        rows=public_api.fetch_harnett_permits(date(2026,12,15),fetch)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["group"],"other")
        self.assertNotIn("Coats",rows[0]["description"])

    def test_dashboard_leads_not_openings(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.PITTSBORO_FIELDS.split(",")]}
            return {"features":[{"attributes":{"OBJECTID":1,"Project_Name":"Example retail","Project_Number":"RZ-1","Status":"Approved","Commercial":"Yes","Date":1797206400000}}]}
        rows=public_api.fetch_pittsboro(date(2026,12,15),fetch)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["group"],"other")
        self.assertIsNone(rows[0]["dates"]["construction_start"])

    def test_business_mentions(self):
        from business_names import mentions, title_mentions
        record={"group":"business","name":"Trader Joe’s tenant upfit","description":"Near Publix"}
        self.assertEqual(title_mentions(record),["Trader Joe's"])
        self.assertEqual(mentions(record),["Publix","Trader Joe's"])
        self.assertEqual(mentions({"group":"business","name":"Target completion date"}),[])
        self.assertEqual(mentions({"group":"homes","description":"Near Walmart"}),[])

    def test_evidence_matching_preserves_locations(self):
        from business_evidence import evidence_groups, opening_label
        a={"group":"business","name":"Publix","site_address":"123 Example Road","link":"https://example.org/a","status":"completed"}
        b={**a,"link":"https://example.org/b"}
        c={**a,"site_address":"456 Example Road"}
        self.assertEqual(sorted(map(len,evidence_groups([a,b,c]))),[1,2])
        self.assertIn("not independently verified",opening_label(a))
    def test_announcement_candidates(self):
        from announcement_leads import parse_feed
        from datetime import datetime, timezone
        raw=b'<rss><channel><item><title>New restaurant opens in Raleigh</title><link>https://example.org/news</link><pubDate>Mon, 14 Dec 2026 12:00:00 GMT</pubDate></item><item><title>New store opens in Denver</title><link>https://example.org/other</link><pubDate>Mon, 14 Dec 2026 12:00:00 GMT</pubDate></item></channel></rss>'
        rows=parse_feed(raw,"Example",datetime(2026,12,15,tzinfo=timezone.utc))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["status"],"unreviewed")

    def test_announcement_html_entities(self):
        from announcement_leads import parse_feed
        from datetime import datetime, timezone
        raw=b'<rss><channel><item><title>New restaurant opens in Raleigh &ndash; downtown</title><link>https://example.org/news</link><pubDate>Mon, 14 Dec 2026 12:00:00 GMT</pubDate></item></channel></rss>'
        rows=parse_feed(raw,"Example",datetime(2026,12,15,tzinfo=timezone.utc))
        self.assertEqual(len(rows),1)
        self.assertIn("downtown",rows[0]["headline"])

    def test_announcement_cdata_declaration_text(self):
        from announcement_leads import parse_feed
        from datetime import datetime, timezone
        raw=b'<rss><channel><item><title>New restaurant opens in Raleigh</title><description><![CDATA[<!DOCTYPE html>]]></description><link>https://example.org/news</link><pubDate>Mon, 14 Dec 2026 12:00:00 GMT</pubDate></item></channel></rss>'
        self.assertEqual(len(parse_feed(raw,"Example",datetime(2026,12,15,tzinfo=timezone.utc))),1)

    def test_johnston_label_value_records(self):
        from johnston_permits import parse_permits
        raw="""<table><tr><td>Permit Number:</td><td>TEST-1</td></tr>
        <tr><td>Permit Date:</td><td>12/10/2026</td></tr>
        <tr><td>Township:</td><td>Clayton</td></tr>
        <tr><td>Owner:</td><td>Private Example</td></tr>
        <tr><td>Permit Number:</td><td>TEST-2</td></tr>
        <tr><td>Permit Date:</td><td>12/11/2026</td></tr></table>"""
        rows=parse_permits(raw,"COMMERCIAL",date(2026,12,15))
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["key"],"johnston:test-1")
        self.assertNotIn("Private Example",str(rows))
        self.assertEqual(rows[0]["status"],"Status unknown")
        self.assertEqual(rows[0]["group"],"other")
    def test_johnston_rejects_unrecognized_response(self):
        from johnston_permits import parse_permits
        with self.assertRaises(RuntimeError):
            parse_permits("<html>Search failed</html>","COMMERCIAL",date(2026,12,15))

    def test_johnston_inline_labels_and_date_formats(self):
        from johnston_permits import parse_permits
        raw="""<table><tr><td>Permit Number: TEST-123</td></tr>
        <tr><td>Permit Date: 10-Dec-2026</td></tr>
        <tr><td>Township: Clayton</td></tr>
        <tr><td>Permit Number: TEST-456</td></tr>
        <tr><td>Permit Date: 2026-12-11</td></tr></table>"""
        rows=parse_permits(raw,"COMMERCIAL",date(2026,12,15))
        self.assertEqual(len(rows),2)
        self.assertNotIn("Clayton",rows[1]["description"])

    def test_harnett_projects_filter_and_privacy(self):
        from datetime import datetime, timezone
        applied=int(datetime(2026,12,10,tzinfo=timezone.utc).timestamp()*1000)
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.HARNETT_PROJECT_FIELDS.split(",")]}
            if "returnIdsOnly" in url:
                return {"objectIds":[1,2,3,4]}
            base={"APPLIED":applied,"STATUS":"Pending","OWNER_NAME":"Private Example"}
            return {"features":[{"attributes":{**base,"OBJECTID":i,"PROJECT_NO":"TEST-"+str(i),"LAND_USE":use,"STATUS":status}} for i,use,status in [(1,"Commercial","Pending"),(2,"Residential","Pending"),(3,"Commercial","Denied"),(4,"Commercial liquor store","Pending")]]}
        rows=public_api.fetch_harnett_projects(date(2026,12,15),fetch)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["key"],"harnett-project:test-1")
        self.assertEqual(rows[0]["status"],"proposed")
        self.assertEqual(rows[0]["group"],"other")
        self.assertNotIn("Private Example",str(rows))
        self.assertIsNone(rows[0]["dates"]["completed"])

    def test_harnett_projects_reject_incomplete_batch(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.HARNETT_PROJECT_FIELDS.split(",")]}
            if "returnIdsOnly" in url:
                return {"objectIds":[1]}
            return {"features":[]}
        with self.assertRaises(RuntimeError):
            public_api.fetch_harnett_projects(date(2026,12,15),fetch)

    def test_announcement_geographic_coverage(self):
        from announcement_leads import LOCAL, SIGNAL
        for town in ("Apex","Coats","Dunn","Benson","Kenly","Selma","Broadway","Durham County","Chatham County"):
            self.assertIsNotNone(LOCAL.search(town))
        for phrase in ("plans to open","set to open","first location","relocates"):
            self.assertIsNotNone(SIGNAL.search(phrase))

    def test_announcement_malformed_body_recovery(self):
        from announcement_leads import parse_feed
        from datetime import datetime, timezone
        raw=b'<rss><channel><item><title>New restaurant opens in Apex</title><link>https://example.org/news</link><pubDate>Mon, 14 Dec 2026 12:00:00 GMT</pubDate><description><b>broken</description></item></channel></rss>'
        rows=parse_feed(raw,"Example",datetime(2026,12,15,tzinfo=timezone.utc))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["status"],"unreviewed")

    def test_national_announcement_location_guard(self):
        from announcement_leads import local_headline
        self.assertFalse(local_headline("New restaurant opens on Broadway","QSR Magazine"))
        self.assertTrue(local_headline("New restaurant opens in Apex, North Carolina","QSR Magazine"))
        self.assertTrue(local_headline("New restaurant opens in Apex","Triangle Food Blog"))

    def test_commerce_index(self):
        from announcement_leads import parse_commerce_index
        from datetime import datetime, timezone
        raw=b'<h2><a href="/news/press-releases/2026/12/10/example">Manufacturer to invest in Sanford</a></h2><time>Thursday, December 10, 2026</time><p>New manufacturing facility</p><h2><a href="/news/press-releases/2026/12/10/other">Manufacturer expands in Charlotte</a></h2><time>Thursday, December 10, 2026</time>'
        rows=parse_commerce_index(raw,datetime(2026,12,15,tzinfo=timezone.utc))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["published"],"2026-12-10")
        self.assertEqual(rows[0]["status"],"unreviewed")

    def test_chamber_ribbon_cutting_dates_and_filter(self):
        from announcement_leads import parse_chamber
        from datetime import datetime, timezone
        raw=b'<a href="/events/details/example-1">Ribbon Cutting: Example Bakery</a><a href="/events/details/example-1">Thursday Jan 28, 2027</a><a href="/events/details/example-2">Grand Opening: Example Liquor Store</a><a href="/events/details/example-2">Thursday Jan 28, 2027</a><a href="/events/details/example-3">Ribbon Cutting: Undated Example</a>'
        rows=parse_chamber(raw,datetime(2026,12,15,tzinfo=timezone.utc))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["event_date"],"2027-01-28")
        self.assertEqual(rows[0]["status"],"unreviewed")

    def test_fuquay_wake_permit_district(self):
        self.assertEqual(public_api.WAKE_DISTRICTS["fuquay-varina"],"Fuquay Varina")

    def test_wake_county_isolated(self):
        def fetch(url):
            if "returnDistinctValues" in url:
                return {"features":[{"attributes":{"DISTRICT":d}} for d in ("Wake County","Knightdale")]}
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.WAKE_FIELDS.split(",")]}
            return {"features":[{"attributes":dict(OBJECTID=i,PERMIT_NUMBER=str(i),
                DISTRICT=d,PERMIT_TYPE="Commercial Building",WORK_CLASS="New Building",
                PROPOSED_USE="Retail")} for i,d in enumerate(("Knightdale","Wake County","Raleigh"))]}
        rows=public_api.fetch_wake_county(date(2026,12,19),fetch)
        self.assertEqual([r["number"] for r in rows],["1"])
        for data in ({"features":[]},{"error":{}},{"features":[],"exceededTransferLimit":True}):
            with self.assertRaises(RuntimeError):
                public_api.fetch_wake_county(date(2026,12,19),lambda url:data)

class PermitHistoryTests(unittest.TestCase):
    def test_same_name_distinct_permits_and_reordered_feed(self):
        first=dict(name="Quantum Park North",source_adapter="morrisville_api",
                   source_id="A",status="approved")
        second=dict(first,source_id="B",status="under construction")
        prev={"quantum park north":dict(first,first_seen="2025-01-01")}
        day=date(2026,12,21)
        rows,_=public_api.merge_preserving(prev,[second,first],day)
        self.assertEqual(rows["quantum park north"]["first_seen"],"2025-01-01")
        self.assertEqual(rows["morrisville_api:b:quantum park north"]["source_id"],"B")
        again,events=public_api.merge_preserving(rows,[first,second],day)
        self.assertEqual(again,rows)
        self.assertFalse(events)
        with self.assertRaises(ValueError):
            public_api.merge_preserving(prev,[first,dict(first,status="completed")],day)

    def test_multiple_sites_under_one_permit(self):
        stops=[dict(name=f"GoTriangle stop {n}",source_id="CD-25-0038 ",
                    source_adapter="morrisville_api",status="under review")
               for n in (2302,2303,2304)]
        prev={r["name"].lower():dict(r,first_seen="2026-12-17") for r in stops}
        rows,events=public_api.merge_preserving(prev,list(reversed(stops)),date(2026,12,21))
        self.assertEqual(set(rows),set(prev))
        self.assertFalse(events)
        self.assertTrue(all(v["first_seen"]=="2026-12-17" for v in rows.values()))

    def test_dispute_never_promotes_one_version(self):
        a=dict(name="Quantum Park North",source_id="A",source_adapter="morrisville_api",status="approved")
        b=dict(a,status="completed")
        c=dict(a,name="Other",source_id="B")
        for batch in ([a,b,c,a],[b,c,a]):
            clean,issues=public_api.review_morrisville(batch)
            self.assertEqual(clean,[c])
            self.assertEqual(issues,["quantum park north"])
            rows,_=public_api.merge_preserving({"quantum park north":a},clean,date(2026,12,21))
            self.assertEqual(rows["quantum park north"],a)
            self.assertIn("other",rows)
