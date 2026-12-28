"""Build a single offline file with the same licensed fonts and branding as comparison.html."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo
import base64
import re

HERE = Path(__file__).resolve().parent
original = (HERE.parent/'comparison.html').read_text(encoding='utf8')
brand = re.search(r'<img src="(data:image/svg\+xml;base64,[^"]+)"',original)[1]
icon = re.search(r'<link rel="icon" [^>]+>', original)[0]
licenses = original.split('<style>',1)[1].split(':root {',1)[0]
assert licenses.count('SIL OPEN FONT LICENSE') >= 2
fonts = re.findall(r'@font-face\s*\{[^}]+\}', original)
assert len(fonts)==3

def read(f):
    return (HERE/f).read_text(encoding='utf8').strip()
def page(role):
    form = read(role+'.html')
    title = 'Record a demo' if role=='record' else 'Private inbox trial'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:; img-src data:; base-uri 'none'; form-action 'none'; connect-src 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta name="referrer" content="no-referrer">
<title>{title} | Emble Labs</title>
{icon}
<style>{licenses}
{''.join(fonts)}
{read('style.css')}</style>
</head>
<body>
<header><img alt="Emble Labs" width="150" height="20" src="{brand}"><span class="mark">Offline worksheet</span></header>
<main>{form}</main>
<footer>Emble Labs · Inbox evaluation <span>Version 1.0</span></footer>
<script>{read('engine.js')}
{read('common.js')}
{read(role+'.js')}</script>
</body></html>'''
record = page('record')
assert record.count('REPLACE_SHEET') == 1
template = page('prepare')
assert template.count('REPLACE_PACKET') == 1
html = template.replace('REPLACE_PACKET',base64.b64encode(record.encode()).decode()).encode()
(HERE/'trial.html').write_bytes(html)
with ZipFile(HERE/'inbox-trial.zip','w') as archive:
    for name, data in [('trial.html',html),('README.md',(HERE/'README.md').read_bytes())]:
        item = ZipInfo(name, date_time=(2026,12,28,0,0,0))
        item.create_system = 3
        item.external_attr = 0o100644 << 16
        archive.writestr(item,data)
