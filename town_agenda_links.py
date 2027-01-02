"""Index dated, public links only. This does not confirm proceedings or decisions."""
from datetime import date,datetime
import hashlib
from urllib.parse import urljoin,urlsplit,unquote
import re
from municipal_check import Links,checked
from municipal_packets import agenda

BOARDS={'aberdeen':('/agendalist.aspx?categoryid=850&id=20824','Town Board'),
        'whispering-pines':('/agendalist.aspx?categoryid=9941','Village Council')}
BASE={'aberdeen':'https://www.townofaberdeen.net','whispering-pines':'https://www.vwpnc.org','vass':'https://www.townofvassnc.gov','foxfire':'https://www.foxfirenc.gov','red-springs':'https://www.redsprings.org'}
FOLDER='/vertical/sites/{554C75D5-A56C-447A-8853-DBFBDEF2285C}/uploads/'

class Index(Links):
    context=''
    def handle_data(self,data):
        super().handle_data(data)
        if not self.active and data.strip():
            self.context=' '.join(data.split())[-150:]

    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        if self.active:
            if '/docview.aspx?' in self.active[0].lower() or self.active[0].lower().startswith('docview.aspx?'):
                self.active[1]=self.context+' '
                self.context=''
            a=dict(attrs)
            for field in ('title','aria-label','alt'):
                if a.get(field):self.active[1]+=' '+a[field]

def links(page,url):
    p=Index()
    p.feed(page)
    for href,label in p.links:
        if not href:continue
        try:u=urlsplit(urljoin(url,href))
        except ValueError:continue
        if u.scheme!='https' or u.netloc!=urlsplit(url).netloc or u.fragment:continue
        yield u,' '.join(label.split())

class DateConflict(ValueError):
    """One official link carries incompatible meeting dates."""

def reconcile(rows, saved=None):
    unique={}
    for row in rows:
        key=row['id']
        prior=unique.get(key) or (saved or {}).get(key)
        if prior and prior['meeting_date']!=row['meeting_date']:
            raise DateConflict(key,prior['meeting_date'],row['meeting_date'])
        unique[key]=row
    return sorted(unique.values(),key=lambda r:r['meeting_date'],reverse=True)

def parse(page,slug,today):
    base=BASE[slug]
    rows=[]
    for u,label in links(page,base):
        path=unquote(u.path)
        if re.search('cancel|reschedul|postpon',path+' '+label,re.I):continue
        if slug in BOARDS:
            if path.lower()!='/docview.aspx' or not re.fullmatch(r'(?:docid=\d{1,10}&doctype=agendaDoc|doctype=agendaDoc&docid=\d{1,10})',u.query,re.I):continue
            stamp=re.search(r'([A-Z][a-z]+ \d{1,2}, 20\d{2}|\d{1,2}/\d{1,2}/(?:20)?\d{2})\b',label)
            if not stamp or not re.search('meeting|session|retreat|hearing',label,re.I):continue
            value=stamp[1]
            fmt='%B %d, %Y' if '/' not in value else ('%m/%d/%Y' if len(value.split('/')[-1])==4 else '%m/%d/%y')
            try:day=datetime.strptime(value,fmt).date()
            except ValueError:continue
            board=BOARDS[slug][1]
        elif slug=='red-springs':
            if u.query or not path.startswith(FOLDER):continue
            name=path[len(FOLDER):]
            if not re.fullmatch(r'[a-z0-9_ .()-]+\.(?:pdf|docx)',name,re.I) or '..' in name:continue
            if not re.search('agenda',name,re.I) or re.search('notice|minut',name,re.I):continue
            stamp=re.search(r'(?<!\d)(\d{1,2})-(\d{1,2})-(20\d\d)(?!\d)',name)
            if not stamp:continue
            try:day=date(int(stamp[3]),int(stamp[1]),int(stamp[2]))
            except ValueError:continue
            board='Town meeting'
        else:
            if path.lower()!='/apps/boards/meetings/viewdoc/agenda.ashx' or not re.fullmatch(r'meetingid=\d{1,10}',u.query,re.I):continue
            stamp=re.search(r'([A-Z][a-z]+ \d{1,2}, 20\d\d)\b',label)
            if not stamp:continue
            try:day=datetime.strptime(stamp[1],'%B %d, %Y').date()
            except ValueError:continue
            board=next((b for b in ['Village Council','Town Council','Planning and Zoning Board','Planning Board','Board of Adjustment'] if b.lower() in label.lower()),'Municipal meeting')
        if not -60<=(today-day).days<=365:continue
        row=agenda(board,day.isoformat(),u.geturl())
        row['id']=slug+'-'+hashlib.sha256(row['url'].encode()).hexdigest()[:20]
        rows.append(row)
    return reconcile(rows)

def eastover_index(page, base, today):
    """Select a listed council archive only, with a January rollover check."""
    listed = list(links(page, base))
    for year in (today.year, today.year-1):
        if year != today.year and today.month != 1:
            break
        for u, label in listed:
            if (u.path == f"/{year}-town-council-meeting-minutes/" and not u.query
                    and label.casefold() == f"{year} town council meeting minutes"):
                return u.geturl(), year
    raise ValueError("Council minutes index not identified")


def collect(slug,today,get=checked,*,failures=None,archive_review=None):
    base=BASE[slug]
    def read(url):
        raw,mime=get(url)
        if mime!='text/html' or len(raw)>=2000000:raise ValueError('Unexpected index')
        return raw.decode('utf8','replace')
    def january(current,archive):
        rows=parse(current,slug,today)
        try:
            previous=read(archive)
        except (OSError,ValueError):
            if failures is None:raise
            failures.append('Previous year meeting archive')
            return rows
        return reconcile(rows+parse(previous,slug,today))
    if slug in BOARDS:
        page=read(base+BOARDS[slug][0])
    elif slug=='red-springs':
        url=base+'/Agendas-Minutes'
        index=list(links(read(url),url))
        def annual(year):
            return {u.geturl() for u,label in index if u.path.lower()=='/index.asp'
               and re.fullmatch(r'(?:DE=[0-9A-F-]{36}&SEC=[0-9A-F-]{36}|SEC=[0-9A-F-]{36}&DE=[0-9A-F-]{36})',u.query,re.I)
               and re.fullmatch(str(year)+r' Agendas (?:and|&) Minutes',label,re.I)}
        pages=annual(today.year)
        if not pages and today.month == 1 and archive_review is not None:
            previous = annual(today.year-1)
            if len(previous) == 1:
                records = parse(read(next(iter(previous))),slug,today)
                if any(row["meeting_date"].startswith(str(today.year-1)+"-") for row in records):
                    archive_review.append(f"{today.year} agenda index not listed. Prior archive checked.")
                    return []
        if len(pages)!=1:raise ValueError('Annual index not identified')
        page=read(next(iter(pages)))
        if today.month==1:
            prior=annual(today.year-1)-pages
            if len(prior)==1:
                return january(page,next(iter(prior)))
    else:
        param='board=65&' if slug=='foxfire' else ''
        listing=base+'/apps/boards/meetings/all.aspx?'+param+'year='
        page=read(listing+str(today.year))
        if today.month==1:
            return january(page,listing+str(today.year-1))
    return parse(page,slug,today)

if __name__=='__main__':
    for slug in BASE:
        try:
            results=collect(slug,date.today())
            print(slug,len(results),results[0]['meeting_date'] if results else 'no dated links')
        except Exception as err:print(slug,type(err).__name__,getattr(err,'code',None))
