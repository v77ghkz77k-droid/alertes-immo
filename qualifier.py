from sources import *

def inspecter(row):
    base,_,cgu,*urls=row
    result=[base,'','']
    try:
        if 'century21' in base: cgu=base+'mentions_legales/'
        cgu=cgu.removesuffix('/honoraires')
        if not cgu: return [base,'conditions à trouver']
        s=normalise(re.sub('<[^>]*>',' ',charger(cgu)))
        m=re.search(r'automatis|robot\b|extraction|scraping|aspirat|collecte de donnees a des fins|interdit de reproduire',s)
        if m: return [base,'à examiner',s[m.start()-45:m.end()+95]]
        if len(s)<400: return [base,'conditions incomplètes']
        u=next((x for x in urls if re.search(r'/(?:location/1/0|a-louer/1|locations?-paris|locations?)/?$',x)),urls[0])
        if re.search(r'diagnostic|estate-property|estimation|honoraires|/vente|vacance',u): return [base,'hors cible']
        result=[base,'lu',u]
        liens=Liens(u,charger(u)).links
        for h,t in liens.items():
            if h!=u and re.search(r'appart|studio|piece|/bien/|/annonce/|/offre/|m²|€|/property/',normalise(h+' '+t)) and not re.search('vente|achat|acheter|maison|agence-|/ville/',h):
                result.append(h+' '+normalise(t)[:100])
        return result
    except Exception as e: return [base,diagnostic(e)]
if __name__=='__main__':
    with open('audit.csv',encoding='utf-8-sig') as f:
        rows=[r for r in csv.reader(f,delimiter=';') if len(r)>3 and r[1]=='piste' and 'orpi.com' not in r[0]]
    with ThreadPoolExecutor(8) as pool,open('qualification.csv','w') as f:
        for r in pool.map(inspecter,rows):
            csv.writer(f,delimiter=';').writerow(r)
            f.flush()
