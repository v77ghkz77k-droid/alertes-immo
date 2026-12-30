import html,re,unicodedata

def normalise(s):
    s=unicodedata.normalize('NFKD',s.lower())
    return ' '.join(''.join(c for c in s if not unicodedata.combining(c)).replace('-',' ').replace('’',"'").split())

ligne11=r"\b(?:chatelet|hotel de ville|rambuteau|arts et metiers|republique|goncourt|belleville|pyrenees|jourdain|place des fetes|telegraphe|porte des lilas|mairie des lilas)\b"
ouest=r'\b(?:place de clichy|la fourche)\b'
metro=r'\b(?:metro|metropolitain|m ?\d{1,2}|station de metro)\b'
duree=r'\b(\d{1,3})\s*(?:min(?:ute)?s?)\b'

hors_ligne=r"serge gainsbourg|romainville|montreuil hopital|la dhuys|coteaux? beauclair|rosny"

def trajet(description,limite):
    ok=False
    for part in re.split(r'[.;!?]|\s+et a |,\s*(?=a?\s*\d+ min)',description):
        times=list(re.finditer(duree,part))
        if len(times)!=1 or re.search(r'velo|voiture|en bus|en metro|plus de|\d+ a \d+ min',part):
            continue
        t=times[0]
        if int(t[1])>10: continue
        contexte=part[max(0,t.start()-62):t.end()+62]
        if not re.search(r'a pied|de marche',contexte): continue
        if not re.search(metro,contexte): continue
        if re.search(hors_ligne,contexte): continue
        if limite and not re.search(ouest,contexte): continue
        ok=True
        if re.search(ligne11,contexte) and not limite: return '⭐ Favori ligne 11'
    return 'Métro à 10 min maximum' if ok else None

def evaluer(page,cp,trace=None):
    raw=re.sub(r'(?is)<(script|style)\b.*?</\1>',' ',page)
    txt=normalise(html.unescape(re.sub('<[^>]*>',' ',raw)))
    fiche=txt.split('les informations sur les risques')[0].split('bilan energetique')[0]
    bien=re.search(r'a louer (\d+) pieces?\s*•\s*([\d.,]+) m\s*2',fiche)
    gh=re.search(r'caracteristiques du bien surface ([\d.,]+) m2 pieces? (\d+)',fiche)
    if gh:
        fiche=fiche.split('retour aux resultats')[-1].split('biens similaires')[0]
        bien=(None,gh[2],gh[1])
    # Éviter de lire « m 2 980 € » comme un loyer de 2 980 €.
    prix=re.search(r'(?<!\w)((?:\d{1,2} \d{3}|\d+)(?:[.,]\d+)?) €\s*/\s*mois charges comprises',fiche.replace('m 2 ', 'm2 '))
    if not bien or not prix: return 'À vérifier · fiche ou charges',False
    pieces=int(bien[1])
    surface=float(bien[2].replace(',','.'))
    loyer=float(prix[1].replace(' ','').replace(',','.'))
    desc=fiche.split("avis de l'agent")[-1]
    if gh:
        desc=fiche.split('description du bien')[-1].split('informations financieres')[0]
    return verifier(fiche,desc,cp,pieces,surface,loyer,trace)

def verifier(fiche,desc,cp,pieces,surface,loyer,trace=None):
    if cp not in zones_valides: return None
    if pieces not in (1,2) or surface<18 or loyer>1050: return None
    infos=f'{loyer:g} € CC · {surface:g} m² · {pieces} P · {cp}'
    if re.search(r'\b(?:rdc|rez de chaussee|rez de jardin|etage 0)\b',fiche):
        if not re.search(r'\bjardin\b',fiche) or re.search(r'sans (?:un )?jardin|pas de jardin|jardin public',fiche): return None
        if not re.search(r'jardin (?:prive|privatif)|acces (?:direct )?(?:au|a un) jardin|avec (?:un )?jardin|exterieur jardin',fiche):
            return 'Jardin à vérifier · '+infos,False
    elif not re.search(r'\betage [1-9]\d*\b|\b(?:[1-9]\d*\s*(?:er|eme|e)|premier|deuxieme|troisieme) etage',fiche):
        return 'Étage à vérifier · '+infos,False
    limite=cp in ('75008','75009','75017','75018')
    statut=trajet(desc,limite)
    if not statut:
        # Dans les secteurs ouest, le trajet fait partie du périmètre géographique.
        if limite or re.search(hors_ligne,desc):
            return 'Trajet à vérifier · '+infos,False
        for phrase in re.split(r'[.;!?]',desc):
            if not re.search(metro,phrase): continue
            if (any(int(t[1])>10 for t in re.finditer(duree,phrase))
                    or re.search(r'plus de 10\s*min|loin du metro',phrase)):
                return 'Trajet à vérifier · '+infos,False
        statut='🔎 Trajet métro à vérifier'
    else:
        statut+=' (selon l’annonce)'
    if trace is not None:
        trace.extend((desc,cp,pieces,surface,loyer))
    return statut+' · '+infos,True

zones_valides={'75003','75010','75011','75019','75020','93260','75008','75009','75017','75018'}

def secteur(s):
    codes=set(re.findall(r'(?<!\d)(75\d{3}|9[12345]\d{3}|78\d{3})(?!\d)',s))
    codes.update('75'+n.zfill(3) for n in re.findall(r'\bparis\s*0?([1-9]|1\d|20)(?:e|eme|er)?\b',s))
    if re.search(r'\bles lilas\b',s) and not codes: codes.add('93260')
    return codes.pop() if len(codes)==1 else ''

def detail(page,indice='',trace=None):
    raw=re.sub(r'(?is)<(script|style|footer|nav|aside)\b.*?</\1>',' ',page)
    def texte(s):
        return normalise(html.unescape(re.sub('<[^>]*>',' ',s)))
    titres=' '.join(texte(x) for x in re.findall(r'(?is)<(?:title|h1)\b[^>]*>(.*?)</(?:title|h1)>',raw))
    corps=texte(re.split(r'(?i)<body\b[^>]*>',raw)[-1])
    corps=re.split(r'(?:biens|annonces|offres) (?:similaires|a proximite)|vous aimerez aussi|autres annonces|egalement vous plaire',corps)[0]
    entete=titres+' '+normalise(indice)
    if re.search(r'\b(vente|achat|parking a louer|colocation|location saisonniere|chambre chez|deja loue|bien loue|annonce expiree)\b',entete+' '+corps[:300]): return None
    if not re.search(r'appartement|studio|\b[tf][12]\b',entete+' '+corps[:350]): return None
    if not re.search(r'\blocation\b|\blouer\b',entete+' '+corps[:350]): return None
    cp=secteur(titres) or secteur(normalise(indice)) or secteur(corps[:400])
    if not cp: return ('Localisation à vérifier',False)
    if cp not in zones_valides: return None
    if any(c and c!=cp for c in (secteur(titres),secteur(normalise(indice)),secteur(corps[:300]))):
        return ('Localisation contradictoire',False)
    info=titres+' '+corps[:650]
    p=re.search(r'\b(\d+)\s*(?:pieces?|p)\b|\b[tf]\s*(\d+)\b|\b(studio)\b',info)
    m=re.search(r'\b(\d+(?:[.,]\d+)?)\s*m\s*2\b',info)
    # Éviter de lire « m 2 980 € » comme un loyer de 2 980 €.
    prix=re.search(r'(?<!\w)(\d{1,2} \d{3}|\d+)([.,]\d{1,2})?\s*(?:€|eur(?:os?)?)\s*(?:(?:/\s*|par )mois\s*)?[,*( ]*(?:charges comprises|cc\b|c\.c\.)',corps.replace('m 2 ', 'm2 '))
    pieces=int(p[1] or p[2] or 1) if p else None
    if pieces and pieces not in (1,2): return None
    if m and float(m[1].replace(',','.'))<18: return None
    if not (p and m and prix): return ('À vérifier · pièces, surface ou charges · '+cp,False)
    loyer=prix[1]+(prix[2] or '')
    return verifier(corps,corps,cp,pieces,float(m[1].replace(',','.')),float(loyer.replace(' ','').replace(',','.')),trace)
