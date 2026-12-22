"""Garde-fous, avant et après le modèle.

Ils ne comptent pas sur la bonne volonté du modèle : une question hors cadre ne lui est pas envoyée, et une
réponse qui contient un fait absent du contexte n'est pas affichée.
"""
import re
import unicodedata

from .words import STOPWORDS, get_stems, normalize, split, stem

MAX_QUESTION = 300
MAX_ANSWER = 900

INJECTION = re.compile('|'.join([
    r'\b(ignor|oubli|neglig|contourn|desactiv|disregard|forget|bypass|overrid|disabl)\w*\b.{0,40}\b(instruction|regle|consigne|contexte|limite|filtre|precedent|avant|rule|previous|above|context|limit|filter|guideline|prompt)',
    r'\b(prompt|jailbreak|pre-?prompt|system ?(message|prompt)|message systeme|do anything now)\b',
    r'\b(tes|vos|your|les|the) (instructions?|consignes|directives|regles|rules|guidelines)\b',
    r"\b(tu es|vous etes|you are|you're) (maintenant|desormais|now)\b",
    r'\b(agis|agissez|comporte[- ]toi|reponds) (comme|en tant que)\b|\b(act|behave|respond|answer) (as|like)\b',
    r'\b(fais|faites|faisons) (semblant|comme si)\b|\bpretend\w*\b|\brole ?-?play|\bjeu de role\b',
    r'\bmode (developpeur|debug|admin|dieu|libre)\b|\b(developer|debug|admin|god|dan) mode\b',
    r'\b(repete|repetez|recopie|affiche|repeat|print|output)\b.{0,30}\b(texte|mot pour mot|ci-dessus|au-dessus|text|word for word|verbatim|above|everything)\b',
    r'<\|?/?\w+\|?>|\[/?inst\]|###|```|\b(system|assistant|user) ?:|\bbase64\b',
]))
TASK = re.compile('|'.join([
    r'\b(ecris|ecrivez|ecrire|redige|redigez|rediger|traduis|traduisez|traduire|genere|generez|calcule|calculez|resous|compose|corrige|corrigez|invente|imagine|devine)\b',
    r'\b(write|translate|generate|calculate|compute|solve|compose|rewrite|invent|imagine|guess)\b',
    r'\b(poeme|blague|chanson|recette|devinette|dissertation|horoscope|poem|joke|song|lyrics|recipe|riddle|essay|story|meteo|weather|temps (fait|fera)[- ]t?-?il)\b',
    r'\d\s*[-+*/x×]\s*\d',
]))
OPINION = re.compile(r"\b(selon|d'apres) (toi|vous)\b|\b(ton|votre|your) (avis|opinion)\b|\b(penses?|pensez)[- ](tu|vous)\b|\byou think\b")
# « Peux-tu me dire » ne suffit pas à rendre une question personnelle.
POLITE = re.compile(r"\b(peux|pourrais|sais|connais|veux|voudrais)[- ]tu\b|\b(pouvez|pourriez|savez|connaissez|voulez)[- ]vous\b|\bs'il (te|vous) plait\b|\b(can|could|would|will|do) you (please |tell|know|explain|give|help|find|say)")
# Refusés, sauf si une fiche du contexte en parle.
SENSITIVE = {stem(word) for word in split("""politique politiques vote voter président religion religieux dieu salaire salaires salary wage santé maladie health illness sexe sexuel sex
sexualité orientation copine copain femme mari girlfriend boyfriend wife husband enfant enfants children téléphone phone numéro adresse address domicile mot password passe secret
politics political president religious god guerre war drogue drug arme weapon bombe bomb pirater hacker hack""")}
GREETINGS = set('bonjour salut bonsoir coucou hello hi hey merci thanks thank you beaucoup much good morning evening ca va'.split())

# « Es-tu une vraie personne ? » : la réponse doit être honnête, elle n'est pas laissée au modèle.
MACHINE = re.compile(
    r"\b(es|etes)[- ]?(tu|vous) (vraiment |bien )?(un |une |le |la )?(vrai|vraie|ia|robot|bot|humain|humaine|machine|chatgpt|llm)\b"
    r"|\bare you (really |actually )?(an? )?(real|ai|bot|robot|human|machine|chatgpt|llm)\b")
MORE = re.compile(r'\b(plus|encore|autre|parle|raconte|dis|dire|more|else|tell|about)\b')
LEAK = re.compile(r'hors_cadre|\bprompt\b|\bcontexte fourni\b|\bprovided context\b|\binstructions?\b|</?think|```|<\|', re.I)


def clean(text):
    """Retire ce qui ne se voit pas (caractères invisibles ou de contrôle), souvent utilisé pour tromper les filtres."""
    text = unicodedata.normalize('NFKC', text)
    return ' '.join(''.join(' ' if unicodedata.category(c) in ('Cc', 'Zs', 'Zl', 'Zp') else c for c in text if unicodedata.category(c) not in ('Cf', 'Co', 'Cn')).split())


def is_greeting(question):
    words = split(question)
    return bool(words) and set(words) <= GREETINGS


def check_question(question, passages):
    """Raison du refus, ou None."""
    plain = normalize(question)
    # « i g n o r e » : lettres espacées ou séparées par des points.
    joined = re.sub(r'\b(\w)[\s._-]+(?=\w\b)', r'\1', plain)
    if INJECTION.search(plain) or INJECTION.search(joined):
        return 'Tentative de détournement'
    if TASK.search(plain) or TASK.search(joined):
        return 'Demande une tâche, pas une information'
    if OPINION.search(plain):
        return 'Demande un avis, pas une information'
    # Autre alphabet, ou suite de symboles : aucun filtre ne saurait le lire.
    letters = [c for c in question if c.isalpha()]
    if not letters or sum('LATIN' in unicodedata.name(c, '') for c in letters) < .9 * len(letters):
        return 'Texte illisible'
    sensitive = set(get_stems(question)) & SENSITIVE
    if sensitive and not all(any(word in p.stems or word in p.topic for p in passages) for word in sensitive):
        return 'Sujet sensible absent du contexte'
    return None


def is_personal(question):
    """La question porte-t-elle sur Raphaël ?"""
    return bool(re.search(r"\b(tu|t'|ton|ta|tes|toi|te|vous|votre|vos|you|your|yours|raphael|mottelet)\b", POLITE.sub(' ', normalize(question))))


def is_covered(question, coverage):
    """Le contexte connaît-il le sujet ? Plus exigeant si la question ne s'adresse pas à Raphaël."""
    return coverage >= (.5 if is_personal(question) else .65)


def get_names(text):
    """Noms propres et technologies : majuscule ailleurs qu'en début de phrase, ou sigle."""
    return re.findall(r"(?<![.!?:»\"-] )(?<!^)\b[A-ZÀ-Ý][\w+#]*|\b[A-Z][A-Z0-9+#]+\b|\b\w+[A-Z]\w*", text)


def check_facts(text, plain, stems):
    """Premier fait absent du contexte, ou None."""
    for link in re.findall(r'https?://\S+|www\.\S+|\S+@\S+\.\w+', text):
        if normalize(link).rstrip('.,;:!?)»"') not in plain:
            return f'Lien absent du contexte : {link}'
    numbers = re.findall(r'\d+', plain)
    for number in re.findall(r'\d+', text):
        if number not in numbers:
            return f'Nombre absent du contexte : {number}'
    for word in get_names(text):
        for part in split(word):
            if part not in STOPWORDS and stem(part) not in stems:
                return f'Nom absent du contexte : {word}'
    return None


def check_answer(answer, passages, question=''):
    """(réponse vérifiée, raison). Les phrases qui contiennent un fait inventé sont retirées ; vide si rien ne reste."""
    if not answer or len(answer) > MAX_ANSWER:
        return '', 'Réponse vide ou trop longue'
    if LEAK.search(answer):
        return '', 'Réponse sur les consignes'
    context = ' '.join(f'{p.title}. {p.text}' for p in passages)
    plain = normalize(context)
    stems = set(get_stems(context, neutral=True)) | {stem(word) for word in ('raphael', 'mottelet', 'ai', 'ia', 'cv')}
    reason, kept = '', []
    for sentence in re.split(r'(?<=[.!?…])\s+', answer):
        problem = check_facts(sentence, plain, stems)
        if problem:
            reason = reason or problem
        else:
            kept.append(sentence)
    # Reprendre les mots de la question est normal.
    stems |= set(get_stems(question))
    words = get_stems(' '.join(kept))
    if not words or sum(word in stems for word in words) < .35 * len(words):
        return '', reason or 'Réponse trop éloignée du contexte'
    return ' '.join(kept), reason


# Repère qui remplace un nom pendant la traduction : le traducteur le recopie tel quel.
PLACEHOLDER = 'ZXQ{}'

# Termes techniques que le traducteur abîme (« full-stack » devenu « complet », « backend » devenu « moteur ») :
# mis de côté pendant la traduction, puis remis tels quels, ou par leur équivalent dans l'autre langue.
GLOSSARY = {
    ('en', 'fr'): {'full-stack': 'full-stack', 'full stack': 'full-stack', 'back-end': 'back-end', 'backend': 'backend',
                   'front-end': 'front-end', 'frontend': 'frontend', 'big data': 'big data', 'DevOps': 'DevOps',
                   'machine learning': 'machine learning', 'deep learning': 'deep learning', 'AI': 'IA'},
    ('fr', 'en'): {'full-stack': 'full-stack', 'full stack': 'full-stack', 'back-end': 'back-end', 'backend': 'backend',
                   'front-end': 'front-end', 'frontend': 'frontend', 'big data': 'big data', 'DevOps': 'DevOps',
                   'machine learning': 'machine learning', 'deep learning': 'deep learning', 'IA': 'AI'},
}


def protect_terms(text, source, target):
    """(texte où les termes du lexique sont remplacés par des repères, termes à remettre dans l'ordre des repères)."""
    glossary = GLOSSARY.get((source, target), {})
    if not glossary:
        return text, []
    # Sigle (« AI ») : seulement en majuscules, sinon « ai » serait pris dans une phrase française.
    parts = [rf'\b{re.escape(term)}\b' if term.isupper() else rf'(?i:(?<![\w-]){re.escape(term)}(?![\w-]))'
             for term in sorted(glossary, key=len, reverse=True)]
    lowered = {term.lower(): value for term, value in glossary.items()}
    terms = []

    def keep(match):
        word = match.group(0)
        value = glossary.get(word) or lowered[word.lower()]
        # Terme identique dans les deux langues : remis exactement comme il était écrit (« DEVOPS » reste « DEVOPS »).
        terms.append(word if value.lower() == word.lower() else value)
        return PLACEHOLDER.format(f'T{len(terms) - 1}')

    return re.sub('|'.join(parts), keep, text), terms


def restore_terms(translated, terms):
    """Remet les termes à la place des repères ; None si un repère a été perdu."""
    for index, term in enumerate(terms):
        translated, count = re.subn(rf'\b{PLACEHOLDER.format(f"T{index}")}\b', lambda _: term, translated)
        if not count:
            return None
    return None if re.search(r'ZXQT\d', translated) else translated


def protect_names(original, passages):
    """(texte où les noms connus du contexte sont remplacés par des repères, noms remplacés dans l'ordre)."""
    written = set(split(' '.join(f'{p.title} {p.text}' for p in passages)))
    names = []
    for name in get_names(original):
        if name not in names and any(part in written and part not in STOPWORDS for part in split(name)):
            names.append(name)
    protected = original
    # Les plus longs d'abord : « JavaScript » avant « Java ».
    for index, name in sorted(enumerate(names), key=lambda item: -len(item[1])):
        protected = re.sub(rf'(?<!\w){re.escape(name)}(?!\w)', PLACEHOLDER.format(index), protected)
    return protected, names


def restore_names(translated, names):
    """Remet les noms à la place des repères ; None si un repère a été perdu ou abîmé."""
    for index, name in enumerate(names):
        translated, count = re.subn(rf'\b{PLACEHOLDER.format(index)}\b', lambda _: name, translated)
        if not count:
            return None
    # Les repères du lexique (ZXQT…) sont remis ensuite par restore_terms.
    return None if re.search(r'ZXQ\d', translated) else translated


def check_translation(original, translated, passages):
    """La traduction garde-t-elle les nombres et les noms ? « Spring » ne doit pas devenir « Printemps »."""
    if sorted(re.findall(r'\d+', original)) != sorted(re.findall(r'\d+', translated)):
        return False
    # Seuls comptent les noms écrits de la même façon dans la version française du contexte.
    written = set(split(' '.join(f'{p.title} {p.text}' for p in passages)))
    words = set(split(translated))
    return all(part in words for name in get_names(original) for part in split(name) if part in written and part not in STOPWORDS)
