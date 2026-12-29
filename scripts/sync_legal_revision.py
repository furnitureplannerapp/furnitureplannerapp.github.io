from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin,urlsplit
import re,zipfile,os
r=Path(__file__).resolve().parents[1]; origin='https://furnitureplannerapp.github.io'; rev='2027-01-01'
# Generate revision pages from canonical documents, keeping navigation to live site except legal links.
for lang in ('','pl','de','es','fr','uk','tr'):
 for page in ('terms-of-use','privacy-policy'):
  src=r/lang/page/'index.html'; s=src.read_text(); base=origin+'/'+('/'.join(filter(None,[lang,page])))+'/'
  if page=='terms-of-use':
   s=re.sub(r'\sdata-document-version="[^"]*"','',s); s=re.sub(r'<body\b',f'<body data-document-version="{rev}"',s,count=1); src.write_text(s)
  soup=BeautifulSoup(s,'html.parser')
  for tag in soup.find_all(True):
   for attr in ('href','src','content'):
    v=tag.get(attr)
    if not isinstance(v,str) or not v or v.startswith(('#','mailto:','tel:')): continue
    if attr=='content' and tag.get('property')!='og:url': continue
    u=urljoin(base,v); p=urlsplit(u)
    if p.netloc!='furnitureplannerapp.github.io': continue
    path=p.path
    if re.fullmatch(r'/(?:pl/|de/|es/|fr/|uk/|tr/)?(?:terms-of-use|privacy-policy)/',path): path=f'/archive/{rev}'+path
    tag[attr]=path+('?' + p.query if p.query else '')+('#'+p.fragment if p.fragment else '')
    if tag.name=='link' and ('canonical' in tag.get('rel',[]) or 'alternate' in tag.get('rel',[])) or attr=='content': tag[attr]=origin+tag[attr]
  soup.head.append(soup.new_tag('meta',attrs={'name':'robots','content':'noindex,follow'}))
  dest=r/'archive'/rev/lang/page/'index.html'; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_text(str(soup),encoding='utf-8')
