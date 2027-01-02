import unittest
from town_agenda_links import collect,parse,date,FOLDER
DAY=date(2026,12,27)
class AgendaChecks(unittest.TestCase):
    def test_board(self):
        a='<a href="/apps/boards/meetings/viewdoc/agenda.ashx?meetingid=8194" title="download Agenda (PDF) - February 9, 2026 6:00 PM Town Council Regular Meeting">PDF</a>'
        for slug in ('vass','foxfire'):
            rows=parse(a+a+a.replace('agenda.ashx','minutes.ashx')+a.replace('/apps','https://example.org/apps'),slug,DAY)
            self.assertEqual(len(rows),1)
            self.assertTrue(rows[0]['metadata_only'])
            self.assertEqual(rows[0]['meeting_date'],'2026-02-09')
            for change in ('February 31','Cancelled February 9','May 41'):
                self.assertFalse(parse(a.replace('February 9',change),slug,DAY))
    def test_annual(self):
        def get(url):
            if 'index.asp' in url:
                return (f'<a href="{FOLDER}Boc_Agenda_3-3-2026.docx">file</a><a href="{FOLDER}Minutes_1-2-2026.pdf">x</a>').encode(),'text/html'
            return b'<a href="/index.asp?DE=8E771B75-C5DB-46DE-8F87-9BB83DFD546C&amp;SEC=FEA03E57-6599-476A-96D7-CA29DEFDA259">2026 Agendas and Minutes</a>','text/html'
        self.assertEqual([r['meeting_date'] for r in collect('red-springs',DAY,get)],['2026-03-03'])
        with self.assertRaises(ValueError):collect('red-springs',date(2027,1,1),get)
        review = []
        self.assertEqual(collect('red-springs',date(2027,1,1),get,archive_review=review),[])
        self.assertIn("2027",review[0])
        with self.assertRaises(ValueError):
            collect('red-springs',date(2027,2,1),get,archive_review=[])
        with self.assertRaises(ValueError):
            collect('red-springs',date(2027,1,1),lambda url: (b'empty','text/html') if 'index.asp' in url else get(url),archive_review=[])

    def test_eastover_rollover(self):
        from town_agenda_links import eastover_index
        base = "https://www.eastovernc.com"
        old = '<a href="/2026-town-council-meeting-minutes/">2026 Town Council Meeting Minutes</a>'
        current = old.replace("2026","2027")
        day = date(2027,1,1)
        self.assertEqual(eastover_index(old,base,day)[1],2026)
        self.assertEqual(eastover_index(old+current,base,day)[1],2027)
        with self.assertRaises(ValueError):
            eastover_index(old,base,date(2027,2,1))
        with self.assertRaises(ValueError):
            eastover_index(current.replace('href="/','href="https://example.org/'),base,day)

    def test_board_document_type_and_date(self):
        link='<a href="docview.aspx?docid=11981&amp;doctype=agendaDoc">Agenda</a>'
        for slug,label,day in [('aberdeen','Board Meeting - December 14, 2026','2026-12-14'),('whispering-pines','8/17/26 Special Council Meeting','2026-08-17')]:
            rows=parse('<h3>'+label+'</h3>'+link,slug,DAY)
            self.assertEqual([x['meeting_date'] for x in rows],[day])
            self.assertFalse(parse(label+link.replace('agendaDoc','minutesDoc'),slug,DAY))
            self.assertFalse(parse('Cancelled '+label+link,slug,DAY))
            self.assertFalse(parse(link,slug,DAY))
            reverse=link.replace('docid=11981&amp;doctype=agendaDoc','doctype=agendaDoc&amp;docid=11981')
            self.assertEqual(parse(label+reverse,slug,DAY)[0]['meeting_date'],day)
            self.assertFalse(parse(label+link.replace('agendaDoc','agendaDoc&amp;next=1'),slug,DAY))
    def test_new_year(self):
        calls=[]
        def get(url):
            calls.append(url)
            stamp='January 9, 2027' if url.endswith('2027') else 'December 9, 2026'
            return f'<a href="/apps/boards/meetings/viewdoc/agenda.ashx?meetingid={url[-4:]}">{stamp}</a>'.encode(),'text/html'
        for slug in ('foxfire','vass'):
            calls.clear()
            rows=collect(slug,date(2027,1,2),get)
            self.assertEqual([x['meeting_date'] for x in rows],['2027-01-09','2026-12-09'])
            self.assertEqual(len(calls),2)
            collect(slug,date(2027,2,1),get)
            self.assertEqual(len(calls),3)

    def test_conflicting_links(self):
        from town_agenda_links import DateConflict,reconcile
        a='<a href="/apps/boards/meetings/viewdoc/agenda.ashx?meetingid=123">December 9, 2026</a>'
        b=a.replace('December 9','December 10')
        with self.assertRaises(DateConflict):parse(a+b,'vass',DAY)
        original=parse(a,'vass',DAY)[0]
        with self.assertRaises(DateConflict):reconcile(parse(b,'vass',DAY),{original['id']:original})
        self.assertEqual(original['meeting_date'],'2026-12-09')
        self.assertEqual(reconcile([original,original]),[original])

    def test_failed_archive_retains_current_links(self):
        def get(url):
            if url.endswith('2026'):raise TimeoutError()
            return b'<a href="/apps/boards/meetings/viewdoc/agenda.ashx?meetingid=77">January 8, 2027</a>', 'text/html'
        failures=[]
        rows=collect('vass',date(2027,1,1),get,failures=failures)
        self.assertEqual([row['meeting_date'] for row in rows],['2027-01-08'])
        self.assertEqual(len(failures),1)
