#!/usr/bin/env python3
"""Refresh the pre-publication snapshot of a legal document revision.

Never run against a revision already accepted by users. Explicit confirmation
and an exact revision are required. No network access or deployment occurs.
"""
from pathlib import Path
from urllib.parse import urljoin,urlsplit
import argparse, html, json, re
ROOT=Path(__file__).resolve().parents[1]
ORIGIN='https://furnitureplannerapp.github.io'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--revision',required=True)
parser.add_argument('--confirm-prepublication',action='store_true',required=True)
args=parser.parse_args()
rev=args.revision
config=json.loads((ROOT/'release.json').read_text())
if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',rev):
    parser.error('Invalid revision')
writes={}
for lang in ('','pl','de','es','fr','uk','tr'):
    for kind,page in (('terms','terms-of-use'),('privacy','privacy-policy')):
        if config[kind+'_revision']!=rev: continue
        src=ROOT/lang/page/'index.html'; s=src.read_text(encoding='utf-8')
        base=ORIGIN+'/'+('/'.join(filter(None,[lang,page])))+'/'
        if not re.search(r'<body\b[^>]*\bdata-document-version="'+rev+'"',s): raise ValueError(f'Wrong revision: {src}')
        def transform_tag(m):
            tag=m[0]
            seo=(tag.startswith('<link') and bool(re.search(r'\brel="(?:canonical|alternate)"',tag))) or (tag.startswith('<meta') and 'property="og:url"' in tag)
            def attribute(a):
                name,v=a[1],html.unescape(a[2])
                if name=='content' and not seo:return a[0]
                if not v or v.startswith(('#','mailto:','tel:')):return a[0]
                url=urlsplit(urljoin(base,v))
                if url.netloc!='furnitureplannerapp.github.io':return a[0]
                path=url.path
                legal=re.fullmatch(r'/(?:pl/|de/|es/|fr/|uk/|tr/)?(terms-of-use|privacy-policy)/',path)
                if legal:
                    target_kind='terms' if legal[1]=='terms-of-use' else 'privacy'
                    path=f'/archive/{config[target_kind+"_revision"]}'+path
                u=(ORIGIN if seo else '')+path+('?' + url.query if url.query else '')+('#'+url.fragment if url.fragment else '')
                return f'{name}="{html.escape(u,quote=True)}"'
            return re.sub(r'\b(href|src|content)="([^"]*)"',attribute,tag)
        s=re.sub(r'<(?:a|link|meta|script|img|source)\b[^>]*>',transform_tag,s)
        s=s.replace('</head>','  <meta name="robots" content="noindex,follow">\n </head>',1)
        dest=ROOT/'archive'/rev/lang/page/'index.html'
        writes[dest]=s
if not writes:parser.error('No current documents match the revision')
for dest,s in writes.items():
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(s,encoding='utf-8')
print(f'Refreshed {len(writes)} pre-publication snapshots of {rev}.')
