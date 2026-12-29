import csv,json
def read(name):
 with open(name+'.csv',encoding='utf-8-sig') as f:
  return list(csv.reader(f,delimiter=';'))[1:]
sites=read('sites')
agences=read('agences')
assert len(set(a[3] for a in agences))==len(agences)
print(len(agences),len(sites))
html="""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Agences de Paris et des Lilas</title>
<style>body{background:#f8f6ef;color:#143d34;font:16px/1.5 system-ui;margin:5% auto;padding:0 5%;max-width:850px}h1{font:normal clamp(32px,6vw,54px) Georgia;margin:12px 0}a{color:#006457}article{padding:14px 0;border-top:1px solid #c9d4ca}input,select,button{box-sizing:border-box;font:inherit;padding:12px;border:1px solid #8aafa4;border-radius:10px;background:white;color:inherit;margin:4px 0;width:100%}button{background:#143d34;color:white;cursor:pointer}small{display:block;color:#546960}strong{display:block}header{letter-spacing:2px;font-size:12px}</style>
<header>PARIS & LES LILAS · LOCATION</header><h1>Le carnet des agences</h1>
<p>Recherche souhaitée dans les 3ᵉ, 10ᵉ, 11ᵉ, 19ᵉ et 20ᵉ, aux Lilas et autour de Place de Clichy et de La Fourche.</p>
<p>La recherche porte sur l’adresse des agences. Elles peuvent proposer des biens ailleurs. Les deux listes se recoupent et aucune alerte n’est active.</p>
<select aria-label="Source" id="source"><option>Sites web répertoriés</option><option>Établissements du registre public</option></select>
<input type="search" aria-label="Recherche" placeholder="Nom, rue, code postal…" id="query">
<small id="info"></small><p id="count"></p><main></main><button>Afficher la suite</button>
<script>
const data=DATA, el=s=>document.querySelector(s), fold=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();
let limit=50;
function show(){
const i=el('select').selectedIndex, term=fold(el('input').value).trim();
const rows=data[i].filter(r=>fold(r.slice(0,4).join(' ')).includes(term));
el('#info').textContent=i?'API Recherche d’entreprises · entreprises actives 68.31Z, établissements ouverts. Mandataires et vente seule possibles.':'© contributeurs OpenStreetMap · ODbL · juillet 2026. Coordonnées parfois incomplètes. Liens et activité locative à vérifier.';
el('#count').textContent=rows.length+' fiches';
const main=el('main');main.replaceChildren();
for(const r of rows.slice(0,limit)){
const a=document.createElement('article'),title=document.createElement('strong'),link=document.createElement('a');
title.textContent=(i?r[1]:r[2])||'Agence';
link.href=r[4];link.target='_blank';link.rel='noopener noreferrer';link.textContent=i?'Fiche officielle':'Voir le site';
a.append(title,i?r[2]:[r[3],r[1],r[0]].filter(Boolean).join(' · '),document.createElement('br'),link);
if(!i){const ref=link.cloneNode();ref.href=r[5];ref.textContent='Carte';a.append(' · ',ref)}
main.append(a)}
el('button').hidden=rows.length<=limit}
el('button').onclick=()=>{limit+=50;show()};
el('input').oninput=el('select').onchange=()=>{limit=50;show()};show()
</script></html>"""
open('annuaire.html','w').write(html.replace('DATA',json.dumps([sites,agences],ensure_ascii=False).replace('<',r'\u003c')))
