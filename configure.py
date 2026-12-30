"""Nastavení statického webu bez npm. Použití: python3 configure.py --url https://..."""
import argparse, json, re, html, os
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape
root = Path(__file__).resolve().parent
args = argparse.ArgumentParser()
args.add_argument('--url', default='')
opts = args.parse_args()
config = json.loads((root/'nastaveni.json').read_text())
if opts.url and not config.get('url'): config['url'] = opts.url
url = config.get('url','').rstrip('/')
if url and (urlparse(url).scheme != 'https' or not urlparse(url).netloc or urlparse(url).query or urlparse(url).fragment):
    raise SystemExit('Veřejná URL musí být https:// bez parametrů a fragmentu.')
for key in ('formspreeId','hcaptchaSiteKey'):
    if config.get(key) and not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}',config[key]): raise SystemExit(f'Neplatný údaj: {key}')
phone = config.get('phone','')
if phone and not re.fullmatch(r'\+?[0-9 ()-]{9,20}',phone): raise SystemExit('Zkontrolujte telefonní číslo.')
for key in ('speedDatingUrl','nutritionUrl'):
    if config.get(key) and (urlparse(config[key]).scheme != 'https' or not urlparse(config[key]).netloc): raise SystemExit(f'{key} musí být HTTPS URL.')
config_js = 'window.KLIDNE_IT_CONFIG = '+json.dumps(config,ensure_ascii=False).replace('<','\\u003c')+';'
(root/'assets/config.js').write_text(config_js)
urls = []
for file in sorted(root.glob('**/index.html')):
    path = file.parent.relative_to(root).as_posix()
    page_url = url + ('/' if path == '.' else '/' + path + '/') if url else './'
    text = file.read_text()
    name = html.escape(config.get('name') or 'Klidné IT')
    text = text.replace('Klidné IT',name)
    text = re.sub(r'<link rel="canonical"[^>]*>',f'<link rel="canonical" href="{html.escape(page_url,quote=True)}">',text)
    text = re.sub(r'<meta property="og:url"[^>]*>',f'<meta property="og:url" content="{html.escape(page_url,quote=True)}">',text)
    text = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>','',text,flags=re.S)
    text = re.sub(r'<meta (?:property="og:image[^\"]*"|name="twitter:image") [^>]*>','',text)
    prefix = './' if path == '.' else '../'
    if url:
        image = url+'/assets/social.png'
        text = text.replace('</head>',f'<meta property="og:image" content="{html.escape(image)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:image" content="{html.escape(image)}"></head>')
        schemas = [{'@context':'https://schema.org','@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Domů','item':url+'/'},*([{'@type':'ListItem','position':2,'name':path.replace('-',' '),'item':page_url}] if path != '.' else [])]}]
        if config.get('operator'):
            schemas.append({'@context':'https://schema.org','@type':'LocalBusiness','name':config.get('name') or 'Klidné IT','url':url+'/', 'telephone':phone,'areaServed':['Hlučín','Kravaře','Dolní Benešov','Bolatice','Kobeřice','Ludgeřovice','Opava','Ostrava']})
            if path == 'pomoc-s-it': schemas.append({'@context':'https://schema.org','@type':'Service','name':'IT pomoc pro seniory','provider':{'@type':'LocalBusiness','name':config.get('name') or 'Klidné IT'}})
            if path == 'skoleni': schemas.append({'@context':'https://schema.org','@type':'Course','name':'Školení telefonu a počítače pro seniory','description':'Praktická výuka online, doma a v malé skupině.','provider':{'@type':'Organization','name':config.get('name') or 'Klidné IT'}})
        # Redakční soubor více otázek není QAPage. Žádná neověřená uživatelská otázka se nepublikuje.
        text = text.replace('</head>','<script type="application/ld+json">'+json.dumps(schemas,ensure_ascii=False).replace('<','\\u003c')+'</script></head>')
        urls.append(page_url)
    text = re.sub(r'<div class="mobile-contact"[^>]*>.*?</div>','',text,flags=re.S)
    if phone:
        safe_phone=html.escape(phone,quote=True)
        text=text.replace('</footer>','</footer><div class="mobile-contact"><a href="tel:'+safe_phone+'">Zavolat</a><a href="https://wa.me/'+re.sub(r'\D','',phone)+'">WhatsApp</a></div>')
    if path == 'ochrana-udaju' and config.get('operator'):
        text=text.replace('Před spuštěním musí provozovatel doplnit své jméno nebo název, IČO, sídlo a kontaktní e-mail. Bez těchto údajů není tato informační stránka připravena k ostrému provozu.',html.escape(config['operator']))
    if config.get('travelRate'):
        text=text.replace('Sazba cesty zatím není uvedena; konkrétní cenu dopravy potvrdíme před objednáním.',html.escape(config['travelRate']))
    text=re.sub(r'<a data-related="true"[^>]*>.*?</a>','',text)
    links=''
    for key,label in [('speedDatingUrl','Speed dating'),('nutritionUrl','Nutriční poradenství a hubnutí')]:
        if config.get(key): links+=f'<a data-related="true" href="{html.escape(config[key],quote=True)}" rel="noopener noreferrer">{label}</a>'
    text=text.replace('<h2>Užitečné odkazy</h2>','<h2>Užitečné odkazy</h2>'+links)
    if config.get('formspreeId') and config.get('hcaptchaSiteKey'):
        text=text.replace('<p class="notice">Odesílání zatím není zapnuté. Provozovatel musí doplnit Formspree a hCaptcha.</p>','')
    file.write_text(text)
robots='\n'.join(f'User-agent: {agent}\nAllow: /\n' for agent in ['Googlebot','Bingbot','SeznamBot','OAI-SearchBot','Claude-SearchBot','PerplexityBot','*'])
if url:
    (root/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+escape(u)+'</loc></url>' for u in urls)+'</urlset>')
    robots+='\nSitemap: '+url+'/sitemap.xml\n'
else:
    (root/'sitemap.xml').unlink(missing_ok=True)
(root/'robots.txt').write_text(robots)
print('Nastavení použito.' + (' Sitemap a absolutní metadata jsou připraveny.' if url else ' Sitemap čeká na veřejnou URL.'))
