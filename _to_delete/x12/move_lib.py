import os, re, sys
root = sys.argv[1]  # dossier src
MOVES = {
 'lib/api.js': 'api/site-api.js',
 'lib/server/backend.js': 'api/server/django.js',
 'lib/server/relay.js': 'api/server/django-relay.js',
 'lib/captcha.js': 'components/popup/captcha-pass.js',
 'lib/visits.js': 'components/visits-tracker.js',
 'lib/search.js': 'components/pages/search-index.js',
 'lib/project-animation.js': 'components/pages/project-animation.js',
 'lib/projects.js': 'components/pages/project-images.js',
 'lib/use-panel.js': 'components/pages/use-lateral-panel.js',
 'lib/image-url.js': 'components/pages/Cards/image-url.js',
 'lib/language.jsx': 'site/language.jsx',
 'lib/colors.jsx': 'site/colors.jsx',
 'lib/content.js': 'site/content.js',
}
EXT = ['.js', '.jsx']
files = [os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs if f.endswith(('.js', '.jsx', '.mjs'))]
def resolve(src_file, spec):
    base = os.path.normpath(os.path.join(os.path.dirname(src_file), spec))
    for e in [''] + EXT:
        if base + e in files: return base + e
    return None
new_of = lambda p: MOVES.get(p, p)
changes = {}
for f in files:
    text = open(os.path.join(root, f), encoding='utf-8', newline='').read()
    def fix(m):
        spec = m.group(2)
        if not spec.startswith('.'): return m.group(0)
        target = resolve(f, spec)
        if target is None: return m.group(0)
        rel = os.path.relpath(new_of(target), os.path.dirname(new_of(f)))
        if not rel.startswith('.'): rel = './' + rel
        if os.path.splitext(spec)[1] not in EXT: rel = os.path.splitext(rel)[0]
        return m.group(1) + rel + m.group(3)
    new = re.sub(r"""((?:from|import)\s*\(?\s*['"])([^'"]+)(['"])""", fix, text)
    # commentaires qui citent les anciens chemins
    for a, b in MOVES.items():
        new = new.replace('src/' + a, 'src/' + b)
    new = new.replace('voir lib/server', 'voir api/server')
    changes[f] = new
for f, text in changes.items():
    dest = os.path.join(root, new_of(f))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if new_of(f) == f and text == open(os.path.join(root, f), encoding='utf-8', newline='').read(): continue
    open(dest, 'w', encoding='utf-8', newline='').write(text)
    if new_of(f) != f:
        old = os.path.join(root, f); trash = os.path.join(sys.argv[2], f); os.makedirs(os.path.dirname(trash), exist_ok=True); os.replace(old, trash)
print('ok', len(MOVES))
