"""Veille locale multi-agences. Sans argument, aperçu sans envoi."""
import getpass,json,re,sys,time,secrets
from historique import Historique, profil, plateforme
from criteres import evaluer, detail
from sources import charger, catalogue, extraire, diagnostic, ROOT
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
import csv, os, tempfile
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode

zones={'paris-10':'75010','paris-3':'75003','paris-11':'75011','paris-19':'75019','paris-20':'75020','les-lilas':'93260'}
zones.update({f'paris-{n}':f'750{n:02}' for n in (8,9,17,18)})
def annonces(page,cp):
    return {'https://www.orpi.com'+path for path in re.findall(r'href="(/annonce-location-appartement-[a-z0-9-]+/)"',page) if "-"+cp+"-" in path and not re.search(r"appartement-t(?:[3-9]|[1-9]\d+)-",path)}

INTERVALLE=300
GUY_HOQUET='https://www.guy-hoquet.com/sitemaps/annonces.xml'

def guy_hoquet(xml):
    liens=re.findall(r'<loc>(https://www\.guy-hoquet\.com/agence/[\w-]+/location/appartement-[12]-pieces?-[\w-]+?-(\d{5})-[\w-]+)</loc>',xml)
    return {url:cp for url,cp in liens if cp in zones.values()}

def source(job):
    mode,url=job
    try:
        page=charger(url)
        if mode=='guy':
            fiches=guy_hoquet(page)
        elif mode in zones.values():
            fiches=dict.fromkeys(annonces(page,mode),mode)
        else:
            fiches=extraire(url,page,mode)
        return fiches,'lu' if fiches else 'aucune fiche ciblée reconnue'
    except Exception as e:
        return {},diagnostic(e)

def collecter():
    jobs=list(catalogue())  # Guy Hoquet exclu par ses CGU
    jobs.extend((cp,'https://www.orpi.com/location-immobiliere-'+zone+'/louer-appartement/') for zone,cp in zones.items())
    fiches={}
    with ThreadPoolExecutor(8) as pool, (ROOT/'couverture.csv').open('w',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Page','Résultat','Fiches candidates','Heure locale'])
        for (_,url),(trouvees,etat) in zip(jobs,pool.map(source,jobs)):
            fiches.update(trouvees)
            w.writerow([url,etat,len(trouvees),time.strftime('%Y-%m-%d %H:%M')])
            print(url,etat,len(trouvees),flush=True)
    return fiches

def analyser(item):
    url,cp=item
    try:
        page=charger(url)
        trace=[]
        resultat=detail(page,cp[1],trace) if isinstance(cp,tuple) else evaluer(page,cp,trace)
        if resultat and resultat[1]:
            return (*resultat,profil(page,*trace))
        return resultat
    except Exception as e:
        print('Fiche indisponible',url,diagnostic(e))
        return ('Erreur de lecture',False)

def lot(fiches,cache,seen,debut):
    compte={}
    for url,cp in sorted(fiches.items(),key=lambda x:cache.get(x[0],(-1,))[0]):
        host=urlsplit(url).netloc
        if url in seen or (url in cache and debut-cache[url][0]<3600): continue
        if compte.get(host,0)>=3: continue
        compte[host]=compte.get(host,0)+1
        yield url,cp

def associer(token):
    def api(methode, **params):
        try:
            with urlopen('https://api.telegram.org/bot'+token+'/'+methode,
                         urlencode(params).encode(),timeout=20) as res:
                return json.load(res)['result']
        except Exception as exc:
            erreur=getattr(exc,'code',None)
            if erreur in (401,404):
                sys.exit('Jeton refusé. Vérifie le jeton dans BotFather.')
            if erreur==409:
                sys.exit('Conflit Telegram. Ferme les autres veilles ou vérifie le webhook du bot.')
            sys.exit('Telegram inaccessible. Vérifie la connexion et relance le robot.')

    nom=api('getMe')['username']
    code=secrets.token_hex(6)
    print(f"Sur ton iPhone, ouvre https://t.me/{nom} et touche Démarrer si proposé.")
    print("Envoie uniquement ce code dans la conversation privée avec @"+nom,flush=True)
    print(code,flush=True)
    print("Attente automatique pendant 2 minutes. Inutile d’appuyer sur Entrée.",flush=True)
    fin=time.monotonic()+120
    params={}
    while time.monotonic()<fin:
        for update in api('getUpdates',timeout=5,**params):
            params['offset']=update['update_id']+1
            msg=update.get('message',{})
            chat=msg.get('chat',{})
            if chat.get('type')=='private' and msg.get('text','').strip()==code:
                print('Association réussie. Envoi du message de démarrage…')
                return chat['id']
    sys.exit('Délai expiré. Relance le robot pour obtenir un nouveau code.')


def configurer():
    if not sys.stdin.isatty():
        sys.exit('Ouvre un terminal interactif pour saisir le jeton.')
    token=getpass.getpass('Jeton du bot Telegram (masqué) : ').strip()
    if not re.fullmatch(r'\d+:[\w-]+',token):
        sys.exit('Jeton invalide.')
    return token,associer(token)


def main():
    conf=Path.home()/'.config'/'alertes-immo'/'telegram.json'
    if '--configurer' in sys.argv:
        token,chat=configurer()
        conf.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w',dir=conf.parent,delete=False) as f:
            json.dump(dict(token=token,chat=chat),f)
        os.replace(f.name,conf)
        return
    service='--service' in sys.argv
    active=service or '--telegram' in sys.argv
    state=Path.home()/'.veille-orpi-lily.json'
    historique=Historique(state) if active else None
    if active:
        if service:
            data=json.loads(conf.read_text())
            token,chat=data['token'],data['chat']
        else:
            token,chat=configurer()
        def send(message):
            try:
                payload=urlencode(dict(chat_id=chat,text=message)).encode()
                with urlopen('https://api.telegram.org/bot'+token+'/sendMessage',payload,timeout=20) as res:
                    if not json.load(res)['ok']: raise ValueError()
            except Exception:
                sys.exit('Envoi impossible. Vérifie le jeton, ton identifiant et le démarrage du bot.')
        appareil='Raspberry Pi' if service else 'Mac'
        send(f'Veille multi-agences démarrée sur le {appareil}. 1 050 € CC max · 18 m² min · studio/T2 · priorité ligne 11.')
    cache={}
    precedentes=set()
    while True:
        debut=time.monotonic()
        retenues=[]
        incertaines=[]
        fiches=collecter()
        ordre=sorted(fiches,key=lambda u:u in precedentes)
        relire=list(lot({u:fiches[u] for u in ordre},cache,set(),debut))
        precedentes=set(fiches)
        with ThreadPoolExecutor(8) as pool:
            for (url,_),resultat in zip(relire,pool.map(analyser,relire)):
                cache[url]=(debut,resultat)
        attente=[]
        for url in fiches:
            if url not in cache:
                attente.append(url)
                continue
            resultat=cache[url][1]
            if resultat:
                label,ok=resultat[:2]
                label+=' · '+urlsplit(url).netloc.removeprefix('www.')
                (retenues if ok else incertaines).append((label,url))
        (ROOT/'en-attente.txt').write_text(''.join(u+'\n' for u in attente))
        print(len(attente),'en attente')
        Path(__file__).with_name('a-verifier.txt').write_text(''.join(f'{l}\n{u}\n\n' for l,u in incertaines))
        print(len(retenues),'retenues,',len(incertaines),'à vérifier',flush=True)
        def ordre_alerte(item):
            label,url=item
            connu=active and url in historique.data['anciens']
            return (not connu,plateforme(url),not label.startswith('⭐'),cache[url][1][2]['prix'])
        for label,url in sorted(retenues,key=ordre_alerte):
            if not active:
                print(label,url)
            elif historique.traiter(url,label,cache[url][1][2],send):
                print(label,url)
                time.sleep(1.2)
        if not active: break
        time.sleep(max(0,INTERVALLE-(time.monotonic()-debut)))
if __name__=='__main__': main()
