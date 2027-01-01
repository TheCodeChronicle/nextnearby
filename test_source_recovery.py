from datetime import date, datetime, timezone
import json
import unittest
from pathlib import Path

import announcement_leads as leads
import durham_agendas as durham
import legistar
import pdflist
import render
import scrape

DAY = date(2026,12,19)


class SourceRecovery(unittest.TestCase):
    def test_hidden_events_are_not_public_meetings(self):
        base=dict(EventBodyName="City Council",EventDate="2026-12-20",EventInSiteURL="https://example.org/")
        events=[dict(base,EventId=i,EventAgendaStatusName=status) for i,status in enumerate(("Hidden"," hidden ","Final",None))]
        self.assertEqual([a["id"] for a in legistar.listings(events)],["lg2","lg3"])

    def test_sandhills_announcement_geography(self):
        for town in ("Raeford", "Pinehurst", "Southern Pines", "Spring Lake", "Red Springs", "Vass"):
            self.assertTrue(leads.local_headline("New restaurant opens in "+town+", North Carolina", "QSR Magazine"))
            self.assertFalse(leads.local_headline("New restaurant opens in "+town, "QSR Magazine"))
        self.assertFalse(leads.local_headline("Restaurant opens in Seattle, Washington", "QSR Magazine"))
        self.assertTrue(leads.local_headline("New restaurant opens in Moore County", "QSR Magazine"))

    def test_chamber(self):
        def item(slug,title):
            return f'<item><title>{title}</title><link>https://members.fuquay-varina.com/events/details/{slug}</link></item>'
        content = (2*item("sample-1","01/08/2027 - Ribbon Cutting - Example Bakery") +
                   item("old","03/01/2010 - Grand opening") + item("wrong","02/31/2027 - Grand opening") +
                   item("sample-3","12/20/2026 - Lunch") + item("outside","12/20/2026 - Grand opening").replace("members.","other."))
        raw=f'<rss><channel><title>Upcoming Events</title>{content}</channel></rss>'.encode()
        now=datetime(2026,12,19,tzinfo=timezone.utc)
        rows=leads.parse_chamber_rss(raw,now)
        self.assertEqual([(r["event_date"],r["status"]) for r in rows],[("2027-01-08","unreviewed")])
        with self.assertRaises(ValueError):
            leads.parse_chamber_rss(b"<html/>",now)

    def test_council_identity_and_time(self):
        row=dict(ID=774,Time="2026-12-21T19:00:00-05:00",Name="City Council Meeting",IsAgendaAvailable=True)
        page='showSearchResults(new SearchResults('+json.dumps({"Meetings":[row,dict(row,ID=777,IsAgendaAvailable=False)]})+'));'
        candidates=durham.council(page,DAY)
        self.assertEqual(len(candidates),1)
        rss=dict(id="rss3664",meeting_date="2026-12-21",board="City Council Meeting")
        for active in ([rss],[]):
            merged=durham.merge(active,[],candidates,{"rss3664":rss},DAY)
            self.assertEqual([(a["id"],a["time"]) for a in merged],[("rss3664","19:00")])
            self.assertIn("meetingId=774",merged[0]["file_url"])
        self.assertEqual(durham.merge([rss],[],candidates,{"onbase774":candidates[0]},DAY)[0]["id"],"onbase774")

    def test_docket_extraction(self):
        text="a. Sample Street (Z2600013)\nAttachment: Z2600013 (PDF)\nb. COA2600035 – 204 Place – Work\nB2600018 – County: A request located at 9807 Lane zoned Rural.\nAttachment: B2600018"
        self.assertEqual([x["case"] for x in durham.cases(text)],["Z2600013","COA2600035","B2600018"])
        council="21. Consolidated Annexation – Alexan Farrington\nMotion 1: To adopt\n(PR# 20845)\n22. Zoning Map Change – Missing number\n23. Other\n(PR# 999)"
        rows=durham.cases(council,True)
        self.assertEqual([x["case"] for x in rows],["PR 20845"])
        self.assertIsNone(rows[0]["address"])

    def test_repeated_appearance_is_one_card(self):
        agenda=dict(board="Planning Commission",url="https://example.org/",baseline=True,
                    items=durham.cases("a. 902 Slater Road (Z2500043)"))
        state={"agendas":{str(i):dict(agenda,meeting_date=f"2026-{i}-08") for i in (11,12)}}
        cards=render.build_projects(state,DAY)
        self.assertEqual(len(cards),1)
        self.assertEqual(len(cards[0]["appearances"]),2)
        self.assertIn("902 Slater Road",render.project_card(cards[0]))

    def test_kenly_archive_exception_requires_minutes(self):
        base="https://townofkenly.com"
        broken=base+"/wp-content/uploads/2023/04/May-8-2023-Agenda-CONDENSED.pdf"
        minutes=base+"/wp-content/uploads/2023/06/May-08-2023-minutes-1.pdf"
        agendas=[dict(url=broken),dict(url=base+"/agenda.pdf")]
        self.assertEqual(pdflist.kenly_index("",base,agendas,DAY),(agendas,[],[]))
        active, archive, gaps=pdflist.kenly_index(f'<a href="{minutes}">Minutes</a>',base,agendas,DAY)
        self.assertEqual(active,agendas[1:])
        self.assertEqual(archive[0]["date"],"2023-05-08")
        self.assertEqual(gaps[0]["original"],broken)

    def test_board_minutes_are_linked_not_inferred(self):
        agenda='<h2>Planning Commission (PC)</h2><a href="/AgendaCenter/ViewFile/Agenda/_12082026-3639">Planning Commission</a>'
        link='<a href="/AgendaCenter/ViewFile/Minutes/_12082026-3639">Minutes</a>'
        rows,minutes=durham.board_archive([agenda,agenda+link,agenda+link],scrape.parse_listing,DAY)
        self.assertEqual((len(rows),len(minutes)),(1,1))
        for bad in (link.replace("3639","3638"),link.replace("12082026","12072026"),link.replace('href="/','href="https://example.org/')):
            self.assertEqual(durham.board_archive([agenda+bad],scrape.parse_listing,DAY)[1],[])

    def test_durham_category_search_rejects_wrong_board_and_preserves_minutes(self):
        agenda = '<h2>Planning Commission (PC)</h2><a href="/AgendaCenter/ViewFile/Agenda/_12082026-3639">Meeting</a>'
        minutes = '<a href="/AgendaCenter/ViewFile/Minutes/_12082026-3639">Minutes</a>'
        def fetch(url):
            if url == "rss":
                return b"feed"
            if "CIDs=" in url:
                return (agenda + minutes).encode()
            raise OSError("offline")

        town = dict(agendas=dict(feed="rss", keywords=[]), base="")
        state = dict(agendas={}, minutes=[dict(url="old", date="2025-01-01")])
        rows, errors = durham.read(town, state, DAY, fetch, scrape.parse_listing, lambda *args: [])
        self.assertEqual([row["id"] for row in rows], ["rss3639"])
        self.assertEqual(set(errors).intersection(durham.BOARDS), set(durham.BOARDS[:-1]))
        self.assertEqual(state["minutes_coverage"], "source_error")
        self.assertEqual(len(state["minutes"]), 2)
        self.assertEqual(state["minutes"][-1]["url"], "old")

    def test_durham_current_committee_route_and_absolute_minutes(self):
        self.assertIn("Joint-CityCounty-Planning-Committee-13",durham.BOARDS)
        agenda = '<h2>Joint City-County Planning Committee (JCCPC)</h2><a href="/AgendaCenter/ViewFile/Agenda/_12022026-3637">Meeting</a>'
        link = "<a href='https://www.durhamnc.gov/AgendaCenter/ViewFile/Minutes/_12022026-3637?html=true'>Minutes</a>"
        rows, minutes = durham.board_archive([agenda+link],scrape.parse_listing,DAY)
        self.assertEqual(len(rows),1)
        self.assertEqual(len(minutes),1)
        self.assertEqual(durham.board_archive([agenda+link.replace("www.durhamnc.gov","example.org")],scrape.parse_listing,DAY)[1],[])

    def test_durham_access_denial_stops_same_host_requests_and_keeps_other_sources(self):
        from urllib.error import HTTPError
        calls=[]
        def fetch(url):
            calls.append(url)
            if url.startswith(durham.CENTER):
                raise HTTPError(url,403,"Forbidden",{},None)
            if url==durham.ONBASE:
                row=dict(ID=774,Time="2026-12-21T19:00:00-05:00",Name="City Council Meeting",IsAgendaAvailable=True)
                return ('showSearchResults(new SearchResults('+json.dumps({"Meetings":[row]})+'));').encode()
            return b"feed"
        town=dict(agendas=dict(feed="rss",keywords=[]),base="")
        state=dict(agendas={},minutes=[dict(url="old",date="2025-01-01")])
        rows,errors=durham.read(town,state,DAY,fetch,scrape.parse_listing,lambda *args: [])
        self.assertEqual(sum(url.startswith(durham.CENTER) for url in calls),1)
        self.assertEqual([r["id"] for r in rows],["onbase774"])
        self.assertEqual(state["agenda_access_denials"],{"www.durhamnc.gov":403})
        self.assertEqual(state["minutes_coverage"],"source_error")
        self.assertEqual(state["minutes_checked"],DAY.isoformat())
        self.assertEqual(state["minutes"],[dict(url="old",date="2025-01-01")])
        self.assertTrue(set(durham.BOARDS)<=set(errors))
        coverage = state["durham_source_coverage"]
        self.assertEqual(coverage["checked"], DAY.isoformat())
        self.assertEqual(coverage["council"], "available")
        self.assertEqual(len(coverage["boards"]), 4)
        self.assertEqual(set(coverage["boards"].values()), {"unavailable"})
        self.assertEqual(coverage["minutes"], "source_error")
        self.assertEqual(coverage["cached_minutes"], 1)


    def test_apex_date_from_document_filename(self):
        import municipal_packets
        base = "https://www.apexnc.org"
        good = '<a href="/DocumentCenter/View/12345/12142026-Planning-Board-Agenda">Planning Board Agenda (PDF)</a>'
        bad = good.replace("12142026", "02312026")
        external = good.replace('href="/', 'href="https://example.org/')
        rows, docs = municipal_packets.apex_planning(good + bad + external, base, DAY)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["meeting_date"], "2026-12-14")
        self.assertEqual(docs, [])
        with self.assertRaises(ValueError):
            municipal_packets.apex_planning(bad, base, DAY)

    def test_apex_planning_agendas_and_minutes(self):
        import municipal_packets
        base = "https://www.apexnc.org"
        agenda = '<a href="/DocumentCenter/View/12345/Planning-Board-Agenda">December 14, 2026 Planning Board Agenda</a>'
        minutes = '<a href="/DocumentCenter/View/12346/Planning-Board-Minutes">11-09-2026 (PDF)</a>'
        future = minutes.replace("11-09-2026", "12-30-2026")
        invalid = minutes.replace("11-09-2026", "02-31-2026")
        external = agenda.replace('href="/', 'href="https://example.org/')
        unrelated = minutes.replace("Planning-Board-Minutes", "Annual-Report")
        rows, docs = municipal_packets.apex_planning(agenda*2 + minutes*2 + future + invalid + external + unrelated, base, DAY)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["meeting_date"], "2026-12-14")
        self.assertTrue(rows[0]["metadata_only"])
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["date"], "2026-11-09")
        with self.assertRaises(ValueError):
            municipal_packets.apex_planning(external, base, DAY)

    def test_zebulon_official_agenda_links(self):
        import municipal_packets
        base = "https://www.townofzebulon.org"
        good = '<a href="/sites/default/files/uploads/12-17-2026-boc-agenda.pdf">Agenda</a>'
        invalid = good.replace("12-17-2026", "02-31-2026")
        cancelled = good.replace("boc-agenda", "boc-cancelled-agenda")
        minutes = good.replace("boc-agenda", "boc-minutes")
        external = good.replace('href="/', 'href="https://example.org/')
        unknown = good.replace("boc-agenda", "agenda")
        rows, docs = municipal_packets.zebulon_agendas(good*2 + invalid + cancelled + minutes + external + unknown, base, DAY)
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["board"] for r in rows}, {"Board of Commissioners", "Municipal meeting (board unverified)"})
        self.assertTrue(all(r["meeting_date"] == "2026-12-17" and r["metadata_only"] for r in rows))
        self.assertEqual(docs, [])
        with self.assertRaises(ValueError):
            municipal_packets.zebulon_agendas(external + invalid + cancelled, base, DAY)

    def test_addressnc_transient_retry_and_access_denial(self):
        import addressnc
        from urllib.error import HTTPError
        attempts, delays = [], []
        def transient(ids):
            attempts.append(ids)
            if len(attempts) < 3:
                raise OSError("temporary outage")
            return ["sample"]
        self.assertEqual(addressnc.fetch(iter(["1"]), transient, delays.append), ["sample"])
        self.assertEqual(attempts, [("1",)] * 3)
        self.assertEqual(delays, [1, 2])
        attempts.clear()
        def denied(ids):
            attempts.append(ids)
            raise HTTPError("https://example.org", 403, "Forbidden", {}, None)
        with self.assertRaises(HTTPError):
            addressnc.fetch(["1"], denied, delays.append)
        self.assertEqual(len(attempts), 1)


class DocumentRecovery(unittest.TestCase):
    def test_work_session_is_metadata_only(self):
        import pdflist
        url = ("https://img1.wsimg.com/blobby/go/6b36e31f-9195-45ee-b869-44ca81650be6/"
               "downloads/efee2b62-027c-4a51-b22e-8bce69c7f399/work%20session%20agenda.pdf")
        page = f'<a href="{url}">Agenda</a>' * 2
        header = "Town of Pinebluff\nWork Session\n11:30 A.M.\nJanuary 7, 2026\nAGENDA"
        def parse(text):
            return pdflist.pinebluff_agendas(page, {}, lambda u:b"pdf", lambda pdf:text)
        rows, errors = parse(header)
        self.assertEqual((len(rows),errors),(1,0))
        self.assertEqual(rows[0]["meeting_date"],"2026-01-07")
        self.assertTrue(rows[0]["metadata_only"])
        self.assertEqual(rows[0]["session_kind"],"work_session")
        for bad in ("Minutes "+header, header.replace("7,", "32,"),
                    header.replace("AGENDA","CANCELLED"), header.replace("Pinebluff","Other")):
            self.assertEqual(parse(bad),([],1))

    def test_document_denials_are_host_specific(self):
        import durham_agendas
        from urllib.error import HTTPError
        from unittest.mock import Mock
        state = {"agenda_access_denials":{"www.durhamnc.gov":403}}
        fetch = Mock(side_effect=[b"agenda", HTTPError("https://example.org",429,"busy",{},None)])
        read = durham_agendas.document_reader(state,fetch)
        with self.assertRaises(PermissionError):
            read("https://www.durhamnc.gov/AgendaCenter/")
        self.assertEqual(read(durham_agendas.ONBASE),b"agenda")
        with self.assertRaises(HTTPError):
            read("https://example.org/a")
        with self.assertRaises(PermissionError):
            read("https://example.org/b")
        self.assertEqual(fetch.call_count,2)
        self.assertEqual(state["agenda_deferred_requests"],2)
