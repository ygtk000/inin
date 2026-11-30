# kaynak/app.js'i küçültüp index.html'deki oyun betiğinin yerine koyar.
# Kullanım: python3 kaynak/build.py   (npx ile esbuild indirir; ESBUILD ortam değişkeniyle yol verilebilir)
import os, subprocess, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
esb = os.environ.get('ESBUILD')
cmd = [esb] if esb else ['npx', '-y', 'esbuild@0.24.0']
js = subprocess.run(cmd + [os.path.join(root, 'kaynak/app.js'), '--minify', '--log-level=warning'],
                    check=True, capture_output=True, text=True).stdout.strip()
p = os.path.join(root, 'index.html')
html = open(p, encoding='utf8').read()
marker = '<script>(()=>{'
a = html.index(marker) + len('<script>')
b = html.index('</script>', a)
if html.count(marker) != 1:
    sys.exit('oyun betiği bulunamadı')
open(p, 'w', encoding='utf8').write(html[:a] + js + html[b:])
print('index.html güncellendi:', len(js), 'bayt betik')
