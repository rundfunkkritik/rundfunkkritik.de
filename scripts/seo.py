"""Rundfunkkritik.de – python scripts/seo.py [--write] im Projektordner."""
import re, sys, json, html, datetime
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from xml.etree import ElementTree as ET

BASE = 'https://www.rundfunkkritik.de/'
ORG = {'@type':'Organization','name':'Rundfunkkritik.de','url':BASE}
def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>', ' ', s)).split())

def first(pattern, s):
    m = re.search(pattern, s, re.S|re.I)
    return clean(m[1]) if m else ''

def meta(s, key):
    return first(r'<meta\s+(?:property|name)="'+key+r'"\s+content="([^"]*)"', s)

def validate(fn):
    errors = []
    for key, extract in [('Titel',lambda s:first('<title>(.*?)</title>',s)),
                         ('Beschreibung',lambda s:meta(s,'description'))]:
        val = extract(Path(fn).read_text(encoding='utf8')).casefold()
        if not val:
            errors.append(key+' fehlt')
        for path in Path('.').glob('*.html'):
            if path.name != fn and val and extract(path.read_text(encoding='utf8')).casefold()==val:
                errors.append(key+' identisch mit '+path.name)
    return errors

def run(write=False):
    sm = Path('sitemap.xml')
    xml = sm.read_text(encoding='utf8')
    xml = re.sub(r'  <url>\s*<loc>[^<]*ard_lobb%C3%BCb%C3%BCro_2026.html</loc>.*?</url>\n','',xml,flags=re.S)
    alternate = 'oerr_versagen_juni2026_Teil2.html'
    primary = 'oerr_versagen_juni2026.html'
    groups = {}
    for section in re.findall(r'<section class="cat">(.*?)</section>',Path('themen.html').read_text(encoding='utf8'),re.S):
        for name,label in re.findall(r'<a href="/([^"]+\.html)">(.*?)</a>',section,re.S):
            groups[unquote(name)] = (first('<h2>(.*?)</h2>',section),clean(label))
    urls = [el.text for el in ET.fromstring(xml).findall('.//{*}loc')]
    assert all(u.startswith(BASE) for u in urls)
    names = {unquote(u[len(BASE):]) or 'index.html' for u in urls}
    assert len(names)==len(urls)
    assert not groups.keys()-names-{alternate}
    changes = {}
    if xml!=sm.read_text(encoding='utf8'):
        changes[sm]=xml
    seen = {}
    for name in sorted(n for n in names - {alternate, primary} if n.endswith('.html')):
        path = Path(name)
        assert path.name==name and path.is_file(),name
        old = path.read_text(encoding='utf8')
        s = old.replace('https://rundfunkkritik.de/'+name,BASE+name)
        url = BASE+('' if name=='index.html' else quote(name))
        title = first('<title>(.*?)</title>',s)
        heading = first('<h1[^>]*>(.*?)</h1>',s) or title
        desc = meta(s,'description')
        if not desc:
            paras = [clean(p) for p in re.findall(r'<p\b[^>]*>(.*?)</p>',s,re.S|re.I)]
            desc = next((p for p in paras if len(p)>78),heading)
            if name.startswith("urteil_"):
                desc="Fiktives Urteil zum Rundfunkbeitrag. Ein Gedankenexperiment zur "+("Stattgabe" if name=="urteil_positiv.html" else "Abweisung")+" einer Klage auf Befreiung von der Beitragspflicht."
            if len(desc)>165:
                desc=desc[:162].rsplit(' ',1)[0].rstrip(' ,–:')+' …'
        for k,v in [('title',title),('description',desc)]:
            assert v, name
            if (k,v) in seen:
                raise ValueError(('Doppelt',k,name,seen[k,v]))
            seen[k,v]=name
        tags = []
        if not re.search('<link[^>]+canonical',s,re.I):
            tags.append('<link rel="canonical" href="'+url+'">')
        for key,value in [('description',desc),('og:title',title),('og:description',desc),('og:url',url)]:
            if not meta(s,key):
                attr='name' if key=='description' else 'property'
                tags.append(f'<meta {attr}="{key}" content="{html.escape(value)}">')
        kind={'index.html':'WebSite','themen.html':'CollectionPage'}.get(name,'Article')
        if 'application/ld+json' not in s:
            data={'@context':'https://schema.org','@type':kind,'url':url,'name':ORG['name'] if kind=='WebSite' else title,'description':desc,'inLanguage':'de','publisher':ORG}
            if kind=='Article':
                data.update(headline=heading,author=ORG)
                date=first(r'class="datum">([^<]+)<',s)
                months='Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split()
                m=re.fullmatch(r'(\d+)\. (\w+) (\d{4})',date)
                if m and m[2] in months:
                    data['datePublished']=datetime.date(int(m[3]),months.index(m[2])+1,int(m[1])).isoformat()
            tags.append('<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')+'</script>')
        if tags:
            s=s.replace('</head>','\n'.join(tags)+'\n</head>',1)
        if name in groups and not re.search('data-rk-related|Verwandte Artikel|Weiterlesen|Weiterführende (Beiträge|Artikel)|Weitere (Artikel|Analysen)|Auch interessant|Lesen Sie auch',s,re.I):
            cat,label=groups[name]
            def words(t):
                return set(re.findall('[a-zäöüß]{5,}',t.lower()))-set('warum gegen unter durch wurde haben einen nicht einer diese'.split())
            peers=[n for n in groups if n not in (name,alternate,primary) and groups[n][0]==cat]
            from collections import Counter
            import math
            terms=Counter(words(label+' '+heading+' '+desc))
            freq=Counter(w for n in peers for w in words(groups[n][1]))
            def score(n):
                return sum(math.log((len(peers)+1)/freq[w]) for w in words(groups[n][1]) if w in terms)
            peers.sort(key=lambda n:(-score(n),abs(list(groups).index(name)-list(groups).index(n))))
            links=''.join('<li><a href="/'+quote(n)+'">'+html.escape(groups[n][1])+'</a></li>\n' for n in peers[:3])
            pos=s.rfind('<footer')
            if pos<0: pos=s.rfind('</body>')
            assert pos>0
            if links:
                s=s[:pos]+f'<aside data-rk-related style="max-width:44rem;margin:2rem auto;padding:1rem;line-height:1.6;border-top:1px solid #b69554"><strong>Mehr zum Thema {html.escape(cat)}</strong><ul>{links}</ul></aside>\n'+s[pos:]
        for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>',s,re.S):
            json.loads(block)
        if s!=old: changes[path]=s
    publisher = Path('scripts/veroeffentlichen.py')
    source = publisher.read_text(encoding='utf8')
    if 'seo.validate(' not in source:
        updated = source.replace('    probleme = []', '    probleme = []\n    if cfg["url"] == "https://www.rundfunkkritik.de":\n        import seo\n        probleme.extend(seo.validate(fn))',1)
        updated = updated.replace('        subprocess.run(["git", "add"', '        if cfg["url"] == "https://www.rundfunkkritik.de":\n            import seo\n            seo.run(write=True)\n        subprocess.run(["git", "add"',1)
        assert 'seo.run(' in updated and 'seo.validate(' in updated
        changes[publisher]=updated
    print(len(names),'URLs,',len(changes),'Änderungen')
    if write:
        for path,value in changes.items():
            path.write_text(value,encoding='utf8')
    return len(changes)

if __name__=='__main__':
    write='--write' in sys.argv
    sys.exit(int(bool(run(write)) and not write))
