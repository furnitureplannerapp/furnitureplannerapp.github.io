#!/usr/bin/env python3
"""Update localized, static release metadata. Python 3 standard library only.

Run without arguments to render release.json. After the actual App Store release:
    python3 scripts/update_release.py --date YYYY-MM-DD --privacy-effective-date YYYY-MM-DD --terms-effective-date YYYY-MM-DD
Use --draft to return to the planned state. No network access or deployment occurs.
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
  'updated':'Aktualizacja: {d} · Wersja {v}',
  'effective':'Aktualizacja: {published} · Obowiązuje od: {d} · Wersja {v}',
  'notice':'Dokument przygotowany dla wersji {v}. Data wejścia w życie zostanie podana po wydaniu aplikacji.',
  'support_notice':'Opis przygotowany dla nadchodzącej wersji {v}.',
  'current':'Dokument dla obecnej wersji {v}',
  'current_support':'Pomoc dla obecnej wersji {v}',
  'download':'Pobierz z App Store','download_current':'Pobierz obecną wersję z App Store',
  'history':'Archiwum dokumentów wersji {v} — {d}',
  'privacy':'Polityka prywatności','terms':'Warunki korzystania','support':'Pomoc'
 },
 'en': {
  'months':'January February March April May June July August September October November December'.split(),
  'planned':'Version {v} is coming. We will confirm the release date after publication on the App Store.',
  'released':'Version {v} available on the App Store since {d}.',
  'updated':'Updated: {d} · Version {v}',
  'effective':'Updated: {published} · Effective from: {d} · Version {v}',
  'notice':'Prepared for version {v}. The effective date will be announced after the app is released.',
  'support_notice':'Help prepared for the upcoming version {v}.',
  'current':'Document for the current version {v}',
  'current_support':'Help for the current version {v}',
  'download':'Download on the App Store','download_current':'Get the current version on the App Store',
  'history':'Archived version {v} documents — {d}',
  'privacy':'Privacy Policy','terms':'Terms of Use','support':'Support'
 },
 'de': {
  'months':'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),
  'planned':'Version {v} ist in Vorbereitung. Das Datum bestätigen wir nach Veröffentlichung im App Store.',
  'released':'Version {v} seit {d} im App Store verfügbar.',
  'updated':'Aktualisiert: {d} · Version {v}',
  'effective':'Aktualisiert: {published} · Gültig ab: {d} · Version {v}',
  'notice':'Für Version {v} vorbereitet. Das Gültigkeitsdatum wird nach Veröffentlichung der App bekannt gegeben.',
  'support_notice':'Hilfe für die kommende Version {v}.',
  'current':'Dokument für die aktuelle Version {v}',
  'current_support':'Hilfe zur aktuellen Version {v}',
  'download':'Im App Store laden','download_current':'Aktuelle Version im App Store laden',
  'history':'Archiv: Dokumente der Version {v} — {d}',
  'privacy':'Datenschutzerklärung','terms':'Nutzungsbedingungen','support':'Hilfe'
 },
 'es': {
  'months':'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),
  'planned':'La versión {v} está en preparación. Confirmaremos la fecha tras su publicación en App Store.',
  'released':'Versión {v} disponible en App Store desde el {d}.',
  'updated':'Actualización: {d} · Versión {v}',
  'effective':'Actualización: {published} · Entrada en vigor: {d} · Versión {v}',
  'notice':'Documento preparado para la versión {v}. La fecha de entrada en vigor se anunciará tras el lanzamiento.',
  'support_notice':'Ayuda preparada para la próxima versión {v}.',
  'current':'Documento de la versión actual {v}',
  'current_support':'Ayuda de la versión actual {v}',
  'download':'Descargar en App Store','download_current':'Descargar la versión actual en App Store',
  'history':'Archivo de documentos de la versión {v} — {d}',
  'privacy':'Política de privacidad','terms':'Condiciones de uso','support':'Ayuda'
 },
 'fr': {
  'months':'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(),
  'planned':'La version {v} est en préparation. La date sera confirmée après sa publication sur l’App Store.',
  'released':'Version {v} disponible sur l’App Store depuis le {d}.',
  'updated':'Mise à jour : {d} · Version {v}',
  'effective':'Mise à jour : {published} · Entrée en vigueur : {d} · Version {v}',
  'notice':'Document préparé pour la version {v}. La date d’entrée en vigueur sera annoncée après sa sortie.',
  'support_notice':'Aide préparée pour la prochaine version {v}.',
  'current':'Document de la version actuelle {v}',
  'current_support':'Aide de la version actuelle {v}',
  'download':'Télécharger sur l’App Store','download_current':'Obtenir la version actuelle sur l’App Store',
  'history':'Archives des documents de la version {v} — {d}',
  'privacy':'Politique de confidentialité','terms':'Conditions d’utilisation','support':'Aide'
 },
 'uk': {
  'months':'січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня'.split(),
  'planned':'Версія {v} готується до випуску. Дату підтвердимо після публікації в App Store.',
  'released':'Версія {v} доступна в App Store з {d}.',
  'updated':'Оновлено: {d} · Версія {v}',
  'effective':'Оновлено: {published} · Чинне з: {d} · Версія {v}',
  'notice':'Документ підготовлено для версії {v}. Дату набрання чинності буде оголошено після випуску.',
  'support_notice':'Довідку підготовлено для майбутньої версії {v}.',
  'current':'Документ для поточної версії {v}',
  'current_support':'Довідка для поточної версії {v}',
  'download':'Завантажити з App Store','download_current':'Завантажити поточну версію з App Store',
  'history':'Архів документів версії {v} — {d}',
  'privacy':'Політика конфіденційності','terms':'Умови використання','support':'Допомога'
 },
 'tr': {
  'months':'Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split(),
  'planned':'{v} sürümü hazırlanıyor. Yayın tarihini App Store’da yayımlandıktan sonra doğrulayacağız.',
  'released':'{v} sürümü {d} tarihinden beri App Store’da.',
  'updated':'Güncelleme: {d} · Sürüm {v}',
  'effective':'Güncelleme: {published} · Yürürlük tarihi: {d} · Sürüm {v}',
  'notice':'{v} sürümü için hazırlanmıştır. Yürürlük tarihi uygulama yayımlandıktan sonra açıklanacaktır.',
  'support_notice':'Gelecek {v} sürümü için hazırlanan yardım.',
  'current':'Geçerli {v} sürümünün belgesi',
  'current_support':'Geçerli {v} sürümünün yardımı',
  'download':'App Store’dan indir','download_current':'Geçerli sürümü App Store’dan indir',
  'history':'{v} sürümünün belge arşivi — {d}',
  'privacy':'Gizlilik Politikası','terms':'Kullanım Koşulları','support':'Destek'
 }
}

def display_date(iso, lang):
    d = date.fromisoformat(iso)
    month = COPY[lang]['months'][d.month - 1]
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
    mode.add_argument('--draft', action='store_true', help='Restore planned-release state')
    parser.add_argument('--privacy-effective-date', help='Confirmed effective date of the privacy policy (YYYY-MM-DD)')
    parser.add_argument('--terms-effective-date', help='Confirmed effective date of the Terms of Use (YYYY-MM-DD); deferral rules still apply')
    args = parser.parse_args()
    if args.draft and (args.privacy_effective_date or args.terms_effective_date):
        parser.error('Effective dates cannot be supplied in draft mode.')
    config_path = ROOT / 'release.json'
    config = json.loads(config_path.read_text(encoding='utf-8'))
    if args.date:
        date.fromisoformat(args.date)
        config.update(status='released', release_date=args.date, content_updated=args.date)
    elif args.draft:
        config.update(status='planned', release_date=None, privacy_effective_date=None, terms_effective_date=None)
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
        date.fromisoformat(config['release_date'])
        for key in ('privacy_effective_date','terms_effective_date'):
            if not config.get(key):
                parser.error('Released mode requires explicit privacy and terms effective dates, via flags or release.json.')
            date.fromisoformat(config[key])
    elif config.get('privacy_effective_date') or config.get('terms_effective_date'):
        parser.error('Draft mode must not declare effective dates.')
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
            body = re.sub(r'\sdata-(?:app-version|document-updated|document-effective|release-state)="[^"]*"','',body)
            attrs = f' data-app-version="{version}" data-release-state="{config["status"]}"'
            if page:
                attrs += f' data-document-updated="{config["content_updated"]}"'
                if released and page != 'support':
                    effective_iso = config['privacy_effective_date' if page == 'privacy-policy' else 'terms_effective_date']
                    attrs += f' data-document-effective="{effective_iso}"'
            source = re.sub(r'<body\b[^>]*>',lambda _:body[:-1]+attrs+'>',source,count=1)
            source = re.sub(r'([?&]v=)\d{8}-\d+-content',lambda m:m.group(1)+cache,source)
            if not page:
                status = copy['released'].format(v=version,d=display_date(config['release_date'],lang)) if released else copy['planned'].format(v=version)
                source = replace_one(source,r'<p\b[^>]*\bdata-release-status(?:="[^"]*")?[^>]*>.*?</p>',f'<p class="release-meta" data-release-status>{html.escape(status)}</p>',str(path))
                cta = copy['download'] if released else copy['download_current']
                source, count = re.subn(r'(<a\b[^>]*\bdata-release-download(?:="[^"]*")?[^>]*>).*?(</a>)',lambda m:m.group(1)+html.escape(cta)+m.group(2),source,flags=re.S)
                if count != 1: raise ValueError(f'{path}: expected one download link')
            else:
                key = 'effective' if released and page != 'support' else 'updated'
                iso = config['privacy_effective_date' if page == 'privacy-policy' else 'terms_effective_date'] if key == 'effective' else config['content_updated']
                time = f'<time datetime="{iso}">{html.escape(display_date(iso,lang))}</time>'
                published_iso = config['content_updated']
                published = f'<time datetime="{published_iso}">{html.escape(display_date(published_iso,lang))}</time>'
                meta = copy[key].format(d=time,v=version,published=published)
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
            ET.SubElement(item,'{'+ns+'}lastmod').text=config['content_updated']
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
