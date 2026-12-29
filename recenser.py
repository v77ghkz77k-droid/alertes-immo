import csv,json,subprocess,time,pathlib
cache=pathlib.Path('/tmp/lily-agences-6831')
cache.mkdir(exist_ok=True)
rows={}
with open('agences.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f,delimiter=';')
 w.writerow(['Code postal','Enseigne ou raison sociale','Adresse','SIRET','Fiche officielle'])
 for cp in ['75019','93260','75020','75003','75011','75017','75018','75008','75009']+[f'750{i:02}' for i in [1,2,4,5,6,7,10,12,13,14,15,16]]+['75116']:
  p=1
  while True:
   file=cache/f'{cp}-{p}.json'
   url=f'https://recherche-entreprises.api.gouv.fr/search?activite_principale=68.31Z&code_postal={cp}&etat_administratif=A&per_page=25&page={p}'
   if not file.exists():
    time.sleep(.16)
    raw=subprocess.check_output(['curl','-fsSL','--retry','4','--max-time','25',url])
    json.loads(raw)
    file.write_bytes(raw)
   data=json.loads(file.read_bytes())
   for company in data['results']:
    for e in company['matching_etablissements']:
     s=e['siret']
     if e['etat_administratif']=='A' and e['code_postal']==cp and s not in rows:
      rows[s]=cp
      w.writerow([cp,', '.join(e['liste_enseignes'] or []) or e['nom_commercial'] or company['nom_complet'],e['adresse'],s,'https://annuaire-entreprises.data.gouv.fr/etablissement/'+s])
   if p>=data['total_pages']:break
   p+=1
  f.flush()
  print(cp,len(rows),flush=True)
