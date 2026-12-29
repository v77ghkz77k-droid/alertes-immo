import csv,json
def inside(x,y,ring):
 return sum((b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a for (a,b),(c,d) in zip(ring,ring[1:]))%2
zones=[json.load(open('/tmp/'+v+'.geojson'))['geometry']['coordinates'] for v in ('75056','93045')]
sites=[]
for e in json.load(open('/tmp/ag-osm.json'))['elements']:
 t=e['tags']
 def get(k):
  return t.get('addr:'+k) or t.get('contact:'+k) or t.get(k,'')
 p=e.get('center',e)
 x,y=p['lon'],p['lat']
 for city,zone in zip(['Paris','Les Lilas'],zones):
  if sum(inside(x,y,r) for r in zone)%2:break
 else:continue
 url=get('website') or get('url')
 if not url.startswith(('https://','http://')):continue
 sites.append([city,get('postcode'),get('name') or get('brand'),(get('housenumber')+' '+get('street')).strip(),url,'https://www.openstreetmap.org/'+e['type']+'/'+str(e['id'])])
with open('sites.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f,delimiter=';')
 w.writerow(['Ville','Code postal','Nom','Adresse','Site','© contributeurs OpenStreetMap · ODbL'])
 w.writerows(sorted(sites))
print(len(sites),len(set(r[4] for r in sites)))
