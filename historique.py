"""Historique local des biens et des loyers notifiés, sans texte ni photos bruts."""
import hashlib
import json
import os
import re
import tempfile
from html.parser import HTMLParser
from urllib.parse import urlsplit
from criteres import normalise


class Meta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = {}

    def handle_starttag(self, tag, attrs):
        if tag == 'meta':
            d = dict(attrs)
            key = d.get('property') or d.get('name')
            if d.get('content'):
                self.values[key] = d['content']


def empreinte(s):
    return hashlib.sha256(s.encode()).hexdigest()[:24]


def profil(page, texte, cp, pieces, surface, loyer):
    meta = Meta()
    meta.feed(page)
    photo = urlsplit(meta.values.get('og:image', ''))
    image = ''
    if photo.hostname and not re.search('logo|default|placeholder|fallback', photo.path.lower()):
        image = empreinte(photo.hostname + photo.path)
    desc = normalise(meta.values.get('og:description') or meta.values.get('description', ''))
    if len(desc) < 100:
        desc = re.split(r'description du bien|description de l.appartement', texte)[-1][:1400]
    desc = re.split(r'les informations sur les risques|honoraires|contactez|georisques', desc)[0]
    mots = re.findall(r"[a-z]{3,}", desc)[:130]
    groupes = sorted({empreinte(' '.join(mots[i:i+5])) for i in range(len(mots)-4)})
    adresse = re.search(r"\b(\d{1,4} (?:bis |ter )?(?:rue|avenue|boulevard|place|passage|impasse|quai) (?:de |du |des |la |l')*[a-z]{3,}(?: [a-z]+){0,3})(?=\s*[,.;]| 75\d{3}| 93260|$)", desc)
    etage = re.search(r"\b(?:etage\s*:?\s*(\d+)|(\d+)\s*(?:er|eme|e) etage|(premier|deuxieme|troisieme) etage|(rdc|rez de chaussee|rez de jardin))\b", texte)
    niveau = None
    if etage:
        niveau = int(etage[1] or etage[2] or {'premier':1,'deuxieme':2,'troisieme':3}.get(etage[3],0))
    metro = re.search(r"\bmetro (?:de |du )?([a-z]{4,})", desc)
    return dict(cp=cp, pieces=pieces, surface=surface, prix=round(loyer*100),
                etage=niveau, adresse=empreinte(adresse[1]) if adresse else '',
                metro=metro[1] if metro else '', photo=image, mots=groupes)


def identique(a, b):
    if any(a[k] != b[k] for k in ('cp','pieces')) or abs(a['surface']-b['surface']) > .51:
        return False
    if any(a[k] not in (None,'') and b[k] not in (None,'') and a[k]!=b[k]
           for k in ('adresse','etage')):
        return False
    def commun(k):
        return a[k] not in (None,'') and a[k] == b[k]
    x,y = set(a['mots']),set(b['mots'])
    proches = len(x & y) >= 16 and len(x & y) >= .78 * max(len(x),len(y))
    return bool((proches and (commun('etage') or commun('adresse') or commun('photo'))
                 and (commun('metro') or commun('adresse') or commun('photo') or commun('prix')))
                or (commun('adresse') and commun('etage') and commun('surface')
                    and (commun('photo') or len(x & y)>=6))
                or (commun('photo') and commun('etage') and commun('surface')
                    and (commun('metro') or len(x & y)>=6)))


def plateforme(url):
    host = urlsplit(url).hostname or ''
    return any(host == d or host.endswith('.'+d) for d in
               ('seloger.com','jinka.fr','bienici.com','leboncoin.fr','pap.fr'))


class Historique:
    def __init__(self, path):
        self.path = path
        ancien = json.loads(path.read_text()) if path.exists() else []
        self.data = (dict(anciens=ancien, biens=[]) if isinstance(ancien,list) else ancien)

    def sauver(self):
        with tempfile.NamedTemporaryFile('w', dir=self.path.parent, delete=False) as f:
            json.dump(self.data,f)
        os.replace(f.name,self.path)

    def traiter(self, url, label, fiche, envoyer):
        biens = self.data['biens']
        bien = next((b for b in biens if url in b['urls']),None)
        if bien is None:
            candidats = [b for b in biens if identique(b['profil'],fiche)]
            if len(candidats)==1:
                bien = candidats[0]
        ancien = url in self.data['anciens']
        prix = fiche['prix']
        message = None
        if bien is None:
            if not ancien:
                message = label
        elif prix < bien['minimum']:
            message = f"📉 Baisse de loyer · {bien['minimum']/100:.2f} € → {prix/100:.2f} € CC\n{label}"
        if message:
            envoyer(message+'\n'+url)
        if bien is None:
            bien = dict(profil=fiche, urls=[], minimum=prix)
            biens.append(bien)
        elif url in bien['urls'] and prix >= bien['minimum']:
            return False
        if url not in bien['urls']:
            bien['urls'].append(url)
        bien['minimum'] = min(prix,bien['minimum'])
        if ancien:
            self.data['anciens'].remove(url)
        self.sauver()
        return bool(message)
