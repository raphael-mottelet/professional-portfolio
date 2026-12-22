import sys
root = sys.argv[1]
def edit(path, a, b):
    p = f'{root}/{path}'; s = open(p, encoding='utf-8', newline='').read()
    assert a in s, path; open(p, 'w', encoding='utf-8', newline='').write(s.replace(a, b))
edit('src/components/pages/pages-style/project-open-animation.css', '(lib/project-animation.js)', '(components/pages/project-animation.js)')
edit('src/components/pages/pages-style/search.css', '(lib/search.js)', '(components/pages/search-index.js)')
s = open(f'{root}/README.md', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
new = nl.join([
 "- `src/api/site-api.js` : tous les appels du navigateur au serveur du site (agent, captcha, visites).",
 "- `src/api/server/` : seul lien avec Django, côté serveur (`django.js`), et relais des routes publiques (`django-relay.js`).",
 "- `src/site/` : données communes à tout le site : textes et langue (`language.jsx`), couleurs, contenu fourni par le serveur.",
 "- Le reste vit à côté de son composant : `search-index.js` près de la barre de recherche, `use-lateral-panel.js` près du panneau, `captcha-pass.js` près du captcha, etc."])
edit('README.md', "- `src/lib/api.js` : tous les appels au backend.", new)
print('ok')
