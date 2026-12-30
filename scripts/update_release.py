#!/usr/bin/env python3
"""Update localized, static release metadata. Python 3 standard library only.

Run without arguments to render release.json. When the actual App Store release date is known:
    python3 scripts/update_release.py --date YYYY-MM-DD
App release date does not change legal document dates or revisions. Only before
first publishing a legal revision, deliberately change its dates with the explicit
effective-date flags, then refresh that revision via sync_legal_revision.py.
A released-mode package with release_date=null is ready for publication when the
app is actually available; the home page does not claim a specific release date.
No network access or deployment occurs.
"""
from pathlib import Path
from datetime import date
import argparse
import html
import json
import os
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://furnitureplannerapp.github.io'
LANGUAGES = ('en', 'pl', 'de', 'es', 'fr', 'uk', 'tr')
PAGES = ('', 'support', 'privacy-policy', 'terms-of-use')
COPY = {
 'pl': {
  'months':'stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia'.split(),
  'planned':'Wersja {v} w przygotowaniu. Datę premiery potwierdzimy po publikacji w App Store.',
  'released':'Wersja {v} dostępna w App Store od {d}.',
  'notice':'Dokument przygotowany dla wersji {v}. Data wejścia w życie zostanie podana po wydaniu aplikacji.',
  'support_notice':'Opis przygotowany dla nadchodzącej wersji {v}.',
  'current':'Dokument dla obecnej wersji {v}',
  'current_support':'Pomoc dla obecnej wersji {v}',
  'download':'Pobierz z App Store','download_current':'Pobierz obecną wersję z App Store',
  'privacy':'Polityka prywatności','terms':'Warunki korzystania','support':'Pomoc'
 },
 'en': {
  'months':'January February March April May June July August September October November December'.split(),
  'planned':'Version {v} is coming. We will confirm the release date after publication on the App Store.',
  'released':'Version {v} available on the App Store since {d}.',
  'notice':'Prepared for version {v}. The effective date will be announced after the app is released.',
  'support_notice':'Help prepared for the upcoming version {v}.',
  'current':'Document for the current version {v}',
  'current_support':'Help for the current version {v}',
  'download':'Download on the App Store','download_current':'Get the current version on the App Store',
  'privacy':'Privacy Policy','terms':'Terms of Use','support':'Support'
 },
 'de': {
  'months':'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),
  'planned':'Version {v} ist in Vorbereitung. Das Datum bestätigen wir nach Veröffentlichung im App Store.',
  'released':'Version {v} seit {d} im App Store verfügbar.',
  'notice':'Für Version {v} vorbereitet. Das Gültigkeitsdatum wird nach Veröffentlichung der App bekannt gegeben.',
  'support_notice':'Hilfe für die kommende Version {v}.',
  'current':'Dokument für die aktuelle Version {v}',
  'current_support':'Hilfe zur aktuellen Version {v}',
  'download':'Im App Store laden','download_current':'Aktuelle Version im App Store laden',
  'privacy':'Datenschutzerklärung','terms':'Nutzungsbedingungen','support':'Hilfe'
 },
 'es': {
  'months':'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),
  'planned':'La versión {v} está en preparación. Confirmaremos la fecha tras su publicación en App Store.',
  'released':'Versión {v} disponible en App Store desde el {d}.',
  'notice':'Documento preparado para la versión {v}. La fecha de entrada en vigor se anunciará tras el lanzamiento.',
  'support_notice':'Ayuda preparada para la próxima versión {v}.',
  'current':'Documento de la versión actual {v}',
  'current_support':'Ayuda de la versión actual {v}',
  'download':'Descargar en App Store','download_current':'Descargar la versión actual en App Store',
  'privacy':'Política de privacidad','terms':'Condiciones de uso','support':'Ayuda'
 },
 'fr': {
  'months':'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(),
  'planned':'La version {v} est en préparation. La date sera confirmée après sa publication sur l’App Store.',
  'released':'Version {v} disponible sur l’App Store depuis le {d}.',
  'notice':'Document préparé pour la version {v}. La date d’entrée en vigueur sera annoncée après sa sortie.',
  'support_notice':'Aide préparée pour la prochaine version {v}.',
  'current':'Document de la version actuelle {v}',
  'current_support':'Aide de la version actuelle {v}',
  'download':'Télécharger sur l’App Store','download_current':'Obtenir la version actuelle sur l’App Store',
  'privacy':'Politique de confidentialité','terms':'Conditions d’utilisation','support':'Aide'
 },
 'uk': {
  'months':'січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня'.split(),
  'planned':'Версія {v} готується до випуску. Дату підтвердимо після публікації в App Store.',
  'released':'Версія {v} доступна в App Store з {d}.',
  'notice':'Документ підготовлено для версії {v}. Дату набрання чинності буде оголошено після випуску.',
  'support_notice':'Довідку підготовлено для майбутньої версії {v}.',
  'current':'Документ для поточної версії {v}',
  'current_support':'Довідка для поточної версії {v}',
  'download':'Завантажити з App Store','download_current':'Завантажити поточну версію з App Store',
  'privacy':'Політика конфіденційності','terms':'Умови використання','support':'Допомога'
 },
 'tr': {
  'months':'Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split(),
  'planned':'{v} sürümü hazırlanıyor. Yayın tarihini App Store’da yayımlandıktan sonra doğrulayacağız.',
  'released':'{v} sürümü {d} tarihinden beri App Store’da.',
  'notice':'{v} sürümü için hazırlanmıştır. Yürürlük tarihi uygulama yayımlandıktan sonra açıklanacaktır.',
  'support_notice':'Gelecek {v} sürümü için hazırlanan yardım.',
  'current':'Geçerli {v} sürümünün belgesi',
  'current_support':'Geçerli {v} sürümünün yardımı',
  'download':'App Store’dan indir','download_current':'Geçerli sürümü App Store’dan indir',
  'privacy':'Gizlilik Politikası','terms':'Kullanım Koşulları','support':'Destek'
 }
}

# Independent document metadata and a marketing release message without an assumed date.
DOCUMENT_COPY = {
 'pl': ('Ostatnia aktualizacja: {d}', 'Obowiązuje od {d}', 'Obowiązują od {d}', 'Dokumenty archiwalne — {d}', 'Wersja {v}'),
 'en': ('Last updated: {d}', 'Effective from {d}', 'Effective from {d}', 'Archived documents — {d}', 'Version {v}'),
 'de': ('Letzte Aktualisierung: {d}', 'Gültig ab {d}', 'Gültig ab {d}', 'Archivierte Dokumente — {d}', 'Version {v}'),
 'es': ('Última actualización: {d}', 'En vigor desde el {d}', 'En vigor desde el {d}', 'Documentos archivados — {d}', 'Versión {v}'),
 'fr': ('Dernière mise à jour : {d}', 'En vigueur à compter du {d}', 'En vigueur à compter du {d}', 'Documents archivés — {d}', 'Version {v}'),
 'uk': ('Останнє оновлення: {d}', 'Чинна з {d}', 'Чинні з {d}', 'Архів документів — {d}', 'Версія {v}'),
 'tr': ('Son güncelleme: {d}', 'Yürürlük tarihi: {d}', 'Yürürlük tarihi: {d}', 'Arşiv belgeleri — {d}', '{v} sürümü'),
}
for language, (updated, privacy_date, terms_date, history, released_undated) in DOCUMENT_COPY.items():
    COPY[language].update(updated=updated, privacy_date=privacy_date, terms_date=terms_date,
                          history=history, released_undated=released_undated)

def display_date(iso, lang):
    d = date.fromisoformat(iso)
    month = COPY[lang]['months'][d.month - 1]
    if lang == 'fr' and d.day == 1: return f'1er {month} {d.year}'
    if lang == 'es': return f'{d.day} de {month} de {d.year}'
    if lang == 'de': return f'{d.day}. {month} {d.year}'
    return f'{d.day} {month} {d.year}'

def relative_url(from_file, target):
    result = os.path.relpath(target, from_file.parent).replace(os.sep, '/')
    return result + ('/' if not Path(target).suffix else '')

def replace_one(source, pattern, replacement, name):
    updated, count = re.subn(pattern, lambda _: replacement, source, flags=re.S)
    if count != 1: raise ValueError(f'{name}: expected one marker, found {count}')
    return updated

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--date', help='Actual App Store release date (YYYY-MM-DD)')
    mode.add_argument('--draft', action='store_true', help='Prepare a pre-publication draft; not for use on published legal revisions')
    parser.add_argument('--privacy-effective-date', help='Confirmed effective date of the privacy policy (YYYY-MM-DD)')
    parser.add_argument('--terms-effective-date', help='Confirmed effective date of the Terms of Use (YYYY-MM-DD); deferral rules still apply')
    args = parser.parse_args()
    if args.draft and (args.privacy_effective_date or args.terms_effective_date):
        parser.error('Effective dates cannot be supplied in draft mode.')
    config_path = ROOT / 'release.json'
    config = json.loads(config_path.read_text(encoding='utf-8'))
    if args.date:
        date.fromisoformat(args.date)
        config.update(status='released', release_date=args.date)
    elif args.draft:
        config.update(status='planned', release_date=None)
    for key in ('privacy_effective_date','terms_effective_date'):
        value = getattr(args,key)
        if value is not None:
            date.fromisoformat(value)
            config[key]=value
    if config['status'] not in ('planned','released'): raise ValueError('Unknown release status')
    date.fromisoformat(config['content_updated'])
    date.fromisoformat(config['previous_documents_date'])
    released = config['status'] == 'released'
    if released:
        if config.get('release_date'): date.fromisoformat(config['release_date'])
        for key in ('privacy_effective_date','terms_effective_date'):
            if not config.get(key):
                parser.error('Released mode requires explicit privacy and terms effective dates, via flags or release.json.')
            date.fromisoformat(config[key])
    for kind in ('privacy', 'terms'):
        for suffix in ('revision','document_updated'):
            date.fromisoformat(config[f'{kind}_{suffix}'])
    version = config['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+',version): raise ValueError('Invalid app version')
    cache = config['content_updated'].replace('-','')+'-'+version.replace('.','')+'-content'
    writes = {}
    for lang in LANGUAGES:
        copy = COPY[lang]
        prefix = '' if lang == 'en' else lang
        for page in PAGES:
            path = ROOT / prefix / page / 'index.html'
            source = path.read_text(encoding='utf-8')
            body = re.search(r'<body\b[^>]*>',source).group(0)
            body = re.sub(r'\sdata-(?:app-version|document-version|document-updated|document-effective|release-state)="[^"]*"','',body)
            if not page:
                attrs = f' data-app-version="{version}" data-release-state="{config["status"]}"'
            elif page == 'support':
                attrs = f' data-document-updated="{config["content_updated"]}"'
            else:
                kind = 'privacy' if page == 'privacy-policy' else 'terms'
                attrs = f' data-document-version="{config[kind+"_revision"]}" data-document-updated="{config[kind+"_document_updated"]}"'
                if released:
                    attrs += f' data-document-effective="{config[kind+"_effective_date"]}"'
            source = re.sub(r'<body\b[^>]*>',lambda _:body[:-1]+attrs+'>',source,count=1)
            source = re.sub(r'([?&]v=)\d{8}-\d+-content',lambda m:m.group(1)+cache,source)
            if not page:
                status = (copy['released'].format(v=version,d=display_date(config['release_date'],lang)) if config.get('release_date') else copy['released_undated'].format(v=version)) if released else copy['planned'].format(v=version)
                source = replace_one(source,r'<p\b[^>]*\bdata-release-status(?:="[^"]*")?[^>]*>.*?</p>',f'<p class="release-meta" data-release-status>{html.escape(status)}</p>',str(path))
                cta = copy['download'] if released else copy['download_current']
                source, count = re.subn(r'(<a\b[^>]*\bdata-release-download(?:="[^"]*")?[^>]*>).*?(</a>)',lambda m:m.group(1)+html.escape(cta)+m.group(2),source,flags=re.S)
                if count != 1: raise ValueError(f'{path}: expected one download link')
            else:
                if page == 'support':
                    key, iso = 'updated', config['content_updated']
                elif released:
                    key, iso = kind + '_date', config[kind + '_effective_date']
                else:
                    key, iso = 'updated', config[kind + '_document_updated']
                time = f'<time datetime="{iso}">{html.escape(display_date(iso,lang))}</time>'
                meta = copy[key].format(d=time)
                source = replace_one(source,r'<p\b[^>]*\bclass="document-meta"[^>]*>.*?</p>',f'<p class="document-meta">{meta}</p>',str(path))
                source = re.sub(r'\s*<!-- release-notice:start -->.*?<!-- release-notice:end -->','',source,flags=re.S)
                if not released:
                    old = ROOT/'archive'/config['previous_documents_date']/prefix/page
                    href = relative_url(path,old)
                    notice = copy['support_notice' if page == 'support' else 'notice'].format(v=version)
                    link = copy['current_support' if page == 'support' else 'current'].format(v=config['previous_version'])
                    block = f'\n<!-- release-notice:start --><aside class="release-notice"><p>{html.escape(notice)} <a href="{href}">{html.escape(link)}</a>.</p></aside><!-- release-notice:end -->'
                    source = re.sub(r'(<p\b[^>]*\bclass="document-meta"[^>]*>.*?</p>)',lambda m:m.group(1)+block,source,count=1,flags=re.S)
            old_base = ROOT/'archive'/config['previous_documents_date']/prefix
            links=[]
            for dest,label in [('privacy-policy','privacy'),('terms-of-use','terms'),('support','support')]:
                links.append(f'<a href="{relative_url(path,old_base/dest)}">{html.escape(copy[label])}</a>')
            history = copy['history'].format(v=config['previous_version'],d=display_date(config['previous_documents_date'],lang))
            block='<p class="document-history"><span class="history-label">'+html.escape(history)+'</span>'+' · '.join(links)+'</p>'
            source = replace_one(source,r'<p\b[^>]*\bclass="document-history"[^>]*>.*?</p>',block,str(path))
            writes[path]=source
    # Only current, canonical pages belong in the sitemap, not redirects or noindex archives.
    ns='http://www.sitemaps.org/schemas/sitemap/0.9'
    xhtml='http://www.w3.org/1999/xhtml'
    ET.register_namespace('',ns); ET.register_namespace('xhtml',xhtml)
    urls=ET.Element('{'+ns+'}urlset')
    def url(lang,page):
        parts=([lang] if lang!='en' else [])+([page] if page else [])
        return ORIGIN+'/'+('/'.join(parts)+'/' if parts else '')
    for page in PAGES:
        for lang in LANGUAGES:
            item=ET.SubElement(urls,'{'+ns+'}url')
            ET.SubElement(item,'{'+ns+'}loc').text=url(lang,page)
            ET.SubElement(item,'{'+ns+'}lastmod').text=config[('privacy' if page == 'privacy-policy' else 'terms')+'_document_updated'] if page in ('privacy-policy','terms-of-use') else config['content_updated']
            for alternate in (*LANGUAGES,'x-default'):
                ET.SubElement(item,'{'+xhtml+'}link',rel='alternate',hreflang=alternate,href=url('en' if alternate=='x-default' else alternate,page))
    ET.indent(urls,space='  ')
    sitemap=ET.tostring(urls,encoding='unicode',xml_declaration=False)
    # Validate all inputs before writing any file; repeat runs are idempotent.
    for path,source in writes.items(): path.write_text(source,encoding='utf-8')
    (ROOT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'+sitemap+'\n',encoding='utf-8')
    config_path.write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Updated {len(writes)} pages and sitemap: {version}, {config["status"]}, release date {config["release_date"] or "not set"}.')

if __name__ == '__main__':
    main()
