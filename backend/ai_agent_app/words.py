"""Mots d'un texte, sous une forme comparable : sans accents, sans majuscules, réduits à leur racine."""
import re
import unicodedata

STOPWORDS = set("""
le la les l un une des du de d au aux et ou est es sont suis etes sommes dans pour par sur avec sans sous chez que qu qui quoi quel
quelle quels quelles ce c cet cette ces cela ca mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs je j tu t il elle on nous vous
ils elles me m te se s moi toi lui y en ne n pas plus tres aussi comme si mais donc car afin ainsi a as ai ont avez avons avoir etre ete
fait fais faire faites peux peut pouvez pouvoir veux voulez voudrais aimerais dis dire dites parle parler parlez moi raconte racontez donne donnez montre presente explique
quand comment combien pourquoi ou depuis encore deja actuellement maintenant tout tous toute toutes quelque chose autre autres bien
svp stp plait merci bonjour salut bonsoir utilise utiliser utilises utilisez connais connaissez connaitre savoir sais savez existe liste
the an of and or is are was were am in on at for with by from to that which this these those my mine your yours his her our their i you he she we they it its
be been being have has had do does did doing can could would should will may me him us them what who whom whose when where why how many much
not no as if but so than then there here about tell give show say speak know use used using please thanks hello hi hey some any all more most other also ever already now list explain describe
""".split())

# Mots qui ne disent rien du sujet : ni pour, ni contre.
NEUTRAL = set("""annee annees an ans mois date temps duree jour jours endroit lieu fois periode year years month months day days time long place
raphael mottelet personne homme person exactement vraiment exactly really exemple example detail details question information informations info
prefere preferee preferes preferees favori favorite favoris favorites favourite preferred technique techniques technical principal principale
principaux principales main meilleur meilleure best important importante interessant interessante interesting dernier derniere derniers dernieres
latest last premier premiere first recent recente actuel actuelle current propos sujet topic""".split())


def normalize(text):
    text = unicodedata.normalize('NFKD', text.lower().replace('œ', 'oe').replace('æ', 'ae'))
    return ''.join(c for c in text if not unicodedata.combining(c)).replace('’', "'")


def split(text):
    return re.findall(r'[a-z0-9]+(?:[+#]+)?', normalize(text))


def stem(word):
    """Racine approximative, commune aux formes d'un même mot (développeur, développement, développer)."""
    if word.isdigit() or len(word) <= 3:
        return word
    word = re.sub(r'[sx]$', '', word)
    return word if len(word) <= 4 else re.sub(r'e$', '', word)[:6]


def get_stems(text, neutral=False):
    """Racines des mots qui ont un sens."""
    return [stem(word) for word in split(text) if word not in STOPWORDS and (neutral or word not in NEUTRAL) and (len(word) > 1 or word.isdigit() or word in 'cr')]
