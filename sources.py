import csv, re, time, threading
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
from concurrent.futures import ThreadPoolExecutor
from criteres import normalise

ROOT = Path(__file__).resolve().parent
BOT = 'AlertesImmo'
class Direct(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def lire(url):
    with build_opener(Direct).open(Request(url,headers={'User-Agent':BOT+'/1.0'}),timeout=8) as r:
        data=r.read(8000001)
        if len(data)>8000000:
            raise ValueError('volume')
        return data.decode(r.headers.get_content_charset() or 'utf8','replace')

def net(url):
    p=urlsplit(url)
    if p.scheme not in ('http','https') or not re.fullmatch(r'[a-z0-9.-]+\.[a-z]{2,}',p.netloc.lower()):
        raise ValueError('adresse')
    return urlunsplit(('https',p.netloc.lower(),p.path or '/',p.query,''))

class Acces:
    def __init__(self):
        self.lock=threading.Lock()
        self.expire=self.prochain=0
        self.delai=2

    def attendre(self):
        time.sleep(max(0,self.prochain-time.monotonic()))
        self.prochain=time.monotonic()+self.delai

    def get(self,url):
        with self.lock:
            if time.monotonic()<self.prochain-60:
                raise ValueError('pause')
            if time.monotonic()>self.expire:
                self.attendre()
                try:
                    txt=lire(urljoin(url,'/robots.txt'))
                    if '<html' in txt.lower(): raise ValueError('robots illisible')
                except HTTPError as e:
                    if e.code not in (404,410): raise ValueError('robots HTTP '+str(e.code))
                    txt=''
                self.rules=RobotFileParser()
                # RobotFileParser de Python 3.9 ignore les jokers internes.
                # Bloquer aussi les préfixes concernés en cas de doute.
                lignes=[]
                for l in txt.splitlines():
                    directive,_,val=l.partition(':')
                    if directive.strip().lower()=='disallow' and ('*' in val or '$' in val):
                        l='Disallow: '+(re.split(r'[*$]',val)[0].strip() or '/')
                    lignes.append(l)
                self.rules.parse(lignes)
                rate=self.rules.request_rate(BOT)
                self.delai=max(2,self.rules.crawl_delay(BOT) or 0,rate.seconds/max(1,rate.requests) if rate else 0)
                self.prochain=time.monotonic()+self.delai
                self.expire=time.monotonic()+21600
            if not self.rules.can_fetch(BOT,url): raise ValueError('robots interdit')
            self.attendre()
            try: return lire(url)
            except HTTPError as e:
                if e.code in (403,429,503):
                    retry=e.headers.get('Retry-After','')
                    self.prochain=time.monotonic()+max(3600,int(retry) if retry.isdigit() else 86400)
                raise

acces={}
def charger(url):
    url=net(url)
    for _ in range(4):
        host=urlsplit(url).netloc
        try: return acces.setdefault(host,Acces()).get(url)
        except HTTPError as e:
            if e.code not in (301,302,303,307,308): raise
            dest=net(urljoin(url,e.headers['Location']))
            if host.removeprefix('www.')!=urlsplit(dest).netloc.removeprefix('www.'):
                raise ValueError('redirection externe')
            url=dest
    raise ValueError('redirections')

class Liens(HTMLParser):
    def __init__(self,url,page):
        super().__init__()
        self.url=url
        self.links={}
        self.a=None
        self.feed(page)
    def handle_starttag(self,tag,attrs):
        if tag!='a': return
        self.a=None
        h=dict(attrs).get('href')
        if not h or h.startswith('#'): return
        try: u=net(urljoin(self.url,h))
        except ValueError: return
        if urlsplit(u).netloc.removeprefix('www.')==urlsplit(self.url).netloc.removeprefix('www.'):
            self.a=u
            self.links.setdefault(u,'')
    def handle_data(self,d):
        if self.a: self.links[self.a]+=' '+d
    def handle_endtag(self,tag):
        if tag=='a': self.a=None

def diagnostic(e):
    return 'HTTP '+str(e.code) if isinstance(e,HTTPError) else str(e)[:90]

def sonder(url):
    try:
        liens=Liens(url,charger(url)).links
        locations=[]
        cgu=''
        for u,t in liens.items():
            s=normalise(u+' '+t)
            if re.search('cgu|conditions generales',s) or (not cgu and re.search('mentions[ _]legales',s)): cgu=u
            if re.search(r'\b(locations?|louer|rentals?)\b',s) and not re.search('vacances|saisonni|mettre en|gestion|estimer|vendre|commercial|parking|bureau|local |maison',s):
                locations.append(u)
        locations.sort(key=lambda u:('paris' not in u,'appartement' not in u,len(u)))
        return ['piste' if locations else 'aucun lien identifié',cgu,*locations[:4]]
    except Exception as e: return [diagnostic(e)]

def audit():
    with (ROOT/'sites.csv').open(encoding='utf-8-sig') as f:
        sites=sorted(set(r['Site'] for r in csv.DictReader(f,delimiter=';')))
    hosts={}
    for s in sites+['https://'+h for h in ('www.citya.com','nestenn.com','www.sixiemeavenue.com','www.20emeappart.com')]:
        try:
            u=net(s)
            hosts.setdefault(urlsplit(u).netloc,urljoin(u,'/'))
        except ValueError: pass
    with ThreadPoolExecutor(12) as pool, (ROOT/'audit.csv').open('w',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Accueil','Diagnostic','Conditions','Location 1','Location 2','Location 3','Location 4'])
        for u,r in zip(hosts.values(),pool.map(sonder,hosts.values())):
            w.writerow([u,*r])
            f.flush()
    print(len(sites),len(hosts))
if __name__=='__main__': audit()

# Les pages candidates ne sont jamais activées automatiquement par l'audit.
FORMATS={
    'wordpress':r'^/(?:property|properties|bien|apimo-biens|biens)/[\w%-]+/?$',
    'consultants':r'/annonces/louer/\d+/\d+',
    'gerasco':r'/annonces/location/[^/]+/(?:appartement|studio).*\d+',
    'beausejour':r'/fr/propri%c3%a9t%c3%a9/\d+',
    'nestenn':r'^/(?:appartement|studio)-.*(?:paris|les-lilas).*ref-\d+',
    'verneuil':r'/annonce-immobiliere/location-(?:appartement|studio)-',
    'apimo':r'/propriete/location\+(?:appartement|studio)\+.*\+\d+',
    'agence':r'/location/.*(?:appartement|studio)/(?:[^/]*/)?\d+[-/]|^/location/.*/\d+-appartement',
    'foncia':r'/location/[^/]+/appartement/\d+\.htm',
    'century':r'/trouver_logement/detail/\d+|/annonces/[^?]*?/\d+/',
    'fiche':r'/(?:annonce|offre|bien|biens|immobilier|location|louer|annonces)/.*(?:appartement|studio).*\d{4,}|/\d{3,}-[^/]+\.html',
}

def extraire(url,page,mode):
    from criteres import secteur,zones_valides
    result={}
    for h,t in Liens(url,page).links.items():
        path=urlsplit(h).path.lower()
        if not re.search(FORMATS[mode],path) or re.search(r'/(?:vente|achat|acheter)/',path): continue
        indice=normalise(path+' '+t[:230])
        cp=secteur(normalise(t[:230])) or secteur(indice)
        if 'wre.immo' in h and not cp: continue
        if 'citya.com' in h and not re.search(r'/[a-z]+\d{4,}',path): continue
        if re.search(r'\b(?:[1-9]\d{3}|[2-9] \d{3}) ?€',indice):
            prix=re.search(r'\b(\d ?\d{3}) ?€',indice)
            if prix and int(prix[1].replace(' ',''))>1050: continue
        if cp and cp not in zones_valides: continue
        if mode=='century' and not re.search('location|louer|/mois',indice): continue
        if re.search(r'\b(?:[tf] ?[3-9]|[3-9] pieces?|parking seul|maison|bureau)\b',indice): continue
        result[h]=('multi','location '+indice)
    return result

def catalogue():
    with (ROOT/'connecteurs.csv').open() as f:
        for mode,u in csv.reader(f,delimiter=';'):
            yield mode,u
