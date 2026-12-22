"""Contenu autorisé : la table de contexte et, si le réglage le permet, les fiches du site."""
import math
import re
from dataclasses import dataclass, field

from professional_portfolio_app.models import Education, Experience, Presentation, Project, SocialLink, Translation
from professional_portfolio_app.translation import memory

from .models import AgentContext
from .words import STOPWORDS, get_stems, split, stem

MONTHS = {
    'fr': ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
    'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
}
STATUS = {'fr': {'ongoing': 'en cours', 'terminated': 'terminé'}, 'en': {'ongoing': 'ongoing', 'terminated': 'completed'}}

# Autres mots employés pour chaque rubrique, en français et en anglais.
TOPICS = {
    'Presentation': 'présentation profil portrait qui nom prénom âge vieux métier description biographie toi-même about yourself profile name age old who introduce introduction job',
    'Experience': 'expérience travail travailler travailles emploi poste boulot entreprise société mission stage alternance carrière parcours professionnel métier work working job company career experience internship employer background',
    'Education': 'formation étude études étudier étudié étudiant diplôme école université licence master bac cursus scolaire parcours appris education study studied studies degree school university diploma background learn student',
    'Project': 'projet projets réalisation réalisé créer créé développé application site programme jeu technologie technologies compétence compétences langage langages outil outils framework stack project projects built build made skill skills technology language languages tool tools code coder programmation programming développeur developer github',
    'SocialLink': 'réseau réseaux social sociaux contact contacter joindre lien liens profil github linkedin link links network networks reach contact mail email',
}
# Précisions qui distinguent une fiche d'une rubrique entière : « expérience préférée » n'est pas « dernière expérience ».
SPECIFIERS = {stem(word) for word in split(
    'prefere preferee favori favorite favourite preferred meilleur meilleure best pire worst '
    'dernier derniere latest last premier premiere first')}
TOPIC_NAMES = {
    'fr': {'Presentation': 'Présentation', 'Experience': 'Expérience', 'Education': 'Formation', 'Project': 'Projet', 'SocialLink': 'Réseau social'},
    'en': {'Presentation': 'About me', 'Experience': 'Experience', 'Education': 'Education', 'Project': 'Project', 'SocialLink': 'Social network'},
}
# Mots équivalents dans les questions et dans la table de contexte, une ligne par idée.
SYNONYMS = {}
for line in """
loisir loisirs hobby hobbies passion passions passionné activité activités libre détente leisure interests interest fun
disponible disponibilité dispo commencer débuter préavis available availability start notice
recruter embaucher engager embauche recrutement cdi cdd contrat freelance hire recruit contract
permis conduire véhicule voiture driving licence license car
langue langues anglais espagnol allemand bilingue language languages english spanish german fluent
qualité qualités force forces atout atouts strength strengths strong
défaut défauts faiblesse faiblesses weakness weaknesses weak
objectif objectifs ambition ambitions avenir futur goal goals future plan plans
télétravail distance remote présentiel hybride
mobilité mobile déménager déplacer région relocate relocation move
compétence compétences maîtrise maîtriser savoir-faire skill skills expertise
technologie technologies techno outil outils stack technology tool tools
sport sports football course natation musculation gym
habiter habites vis résider ville live living city based
""".strip().splitlines():
    group = {stem(word) for word in split(line)}
    for word in group:
        SYNONYMS[word] = SYNONYMS.get(word, set()) | group

# Taille du contexte donné au modèle, et d'un morceau de fiche, en caractères.
MAX_CONTEXT = 4500
CHUNK = 700

# « Qui » est un mot outil, sauf quand c'est toute la question.
WHO = {'qui', 'who', 'toi', 'yourself', 'old', 'vieux'}


@dataclass
class Passage:
    title: str
    text: str
    stems: set = field(default_factory=set)
    topic: set = field(default_factory=set)
    # Vient de la table de contexte, et non du contenu du site.
    own: bool = False
    # Fiche d'où vient ce passage : la même dans les deux langues.
    source: tuple = ()
    # Date d'une expérience, pour la remettre dans l'ordre chronologique.
    when: object = None


def collect(settings, language):
    """Tous les passages autorisés, dans la langue demandée."""
    items = list(AgentContext.objects.filter(is_active=True))
    if settings.use_site_content:
        items += [item for model in (Presentation, Experience, Education, Project, SocialLink) for item in model.objects.all()]
    texts = {memory.get_key(text) for item in items if type(item).__name__ in memory.FIELDS for text in memory.get_texts(item)}
    known = {t.key: t for t in Translation.objects.filter(key__in=texts)}
    # Deux fiches identiques n'apportent rien de plus.
    return list({(p.title, p.text): p for item in items for p in build(item, language, known)}.values())


def cut(text):
    """Une longue fiche est découpée entre deux phrases : chaque partie peut être trouvée et lue en entier."""
    parts = ['']
    for sentence in re.split(r'(?<=[.!?;])\s+|\n+', text):
        if parts[-1] and len(parts[-1]) + len(sentence) > CHUNK:
            parts.append('')
        parts[-1] = f'{parts[-1]} {sentence}'.strip()
    return parts


def build(item, language, known):
    name = type(item).__name__

    def read(field, lang=language):
        text = getattr(item, field).strip()
        found = known.get(memory.get_key(text))
        return (found.english if lang == 'en' else found.french) if found else text

    if name == 'AgentContext':
        title, parts = read('title'), [read('content')]
    elif name == 'Presentation':
        title, parts = TOPIC_NAMES[language][name], [read(f) for f in ('firstname', 'name', 'age', 'job', 'description')]
    elif name == 'Experience':
        title = read('title')
        parts = [f"{item.location}, {MONTHS[language][item.date.month - 1]} {item.date.year}, {STATUS[language].get(item.status, '')}", read('description')]
    elif name == 'Education':
        title = read('title')
        parts = [f"{read('level')}, {item.location}, {read('date')}, {STATUS[language].get(item.status, '')}", read('description')]
    elif name == 'Project':
        title, parts = item.name, [item.techs, read('description'), read('details'), item.github or '']
    else:
        title, parts = item.name, [item.link or '']
    text = '. '.join(part.strip().strip(',').rstrip('.') for part in parts if part and part.strip(' ,.'))
    # Les deux langues servent à trouver : une question en anglais peut porter sur une fiche en français.
    both = ' '.join(getattr(known.get(memory.get_key(getattr(item, f))), side, '') for f in memory.FIELDS.get(name, []) for side in ('french', 'english'))
    prefix = '' if name in ('AgentContext', 'Presentation') else f'{TOPIC_NAMES[language][name]} : '
    own = name == 'AgentContext'
    topic = {stem(word) for word in split(TOPICS.get(name, '') or f'{item.keywords} {title}') if word not in STOPWORDS}
    return [Passage(
        title=f'{prefix}{title}', text=part, own=own, topic=topic, source=(name, item.pk),
        when=item.date if name == 'Experience' else None,
        stems=set(get_stems(f'{title} {part} {"" if own else both}', neutral=True))) for part in cut(text)]


def search(question, passages):
    """(passages utiles, part des mots de la question que le contexte connaît)."""
    words = set(get_stems(question))
    if not words:
        words = {stem(word) for word in split(question) if word in WHO}
    if not words or not passages:
        return [], 0
    same = {word: SYNONYMS.get(word, {word}) for word in words}
    frequency = {word: sum(bool(same[word] & p.stems) for p in passages) for word in words}
    covered = [word for word in words if any(same[word] & (p.stems | p.topic) for p in passages)]
    topics = {word for passage in passages for word in passage.topic if not passage.own}
    # « préférée », « meilleure »... ne disent rien du sujet (NEUTRAL), mais désignent une fiche qui les a dans son
    # sujet ou ses mots-clés : « Expérience préférée » répond à « quelle est ton expérience préférée ? ».
    hints = set(get_stems(question, neutral=True)) - words

    def score(passage):
        total = 10 * len(hints & passage.topic) if passage.own else 0
        for word in words:
            rarity = 2 * math.log(1 + len(passages) / max(1, frequency[word]))
            if passage.own:
                # Une fiche précisée (« Expérience préférée ») ne répond à un nom de rubrique que si la question
                # reprend cette précision : sinon elle répondrait à « Quelle est ta dernière expérience ? ».
                narrowed = passage.topic & SPECIFIERS
                if word in topics and narrowed and not narrowed & (words | hints):
                    continue
                # Le sujet et les mots-clés d'une fiche de contexte passent avant tout le reste.
                total += 10 if same[word] & passage.topic else 1 + rarity if same[word] & passage.stems else 0
            else:
                # « projet » désigne la rubrique Projets, même si une formation emploie aussi ce mot.
                total += (4 if word in passage.topic else 0) + ((1 if word in topics else rarity) if same[word] & passage.stems else 0)
        return total

    # Classés à part : une fiche de contexte n'est jamais écartée par le contenu du site, ni l'inverse.
    kept = []
    for own in (True, False):
        scored = [(score(p), p) for p in passages if p.own is own]
        best = max((value for value, _ in scored), default=0)
        kept += [(value, p) for value, p in scored if value and value >= .5 * best]
    kept.sort(key=lambda pair: -pair[0])
    return [p for _, p in kept[:6]], len(covered) / len(words)


def complete(found, passages, only_found=False):
    """Les fiches trouvées, dans la langue du modèle, puis le reste de la table de contexte, dans la limite de ce que le modèle peut lire rapidement.

    Les fiches de contexte passent en tête : écrites par Raphaël pour répondre à une question précise (expérience
    préférée, disponibilité...), elles priment sur le contenu du site quand les deux parlent du même sujet."""
    sources = list(dict.fromkeys(p.source for p in found))
    first = [p for source in sources for p in passages if p.source == source]
    chosen, size = [], 0
    # Le reste de la table seulement quand rien n'a été trouvé (« Que fais-tu le week-end ? ») : sinon le modèle
    # récite toutes les fiches (disponibilité, lieu, contact...) en réponse à une question qui n'en demande qu'une.
    rest = [] if found or only_found else [p for p in passages if p.own and p.source not in sources]
    for passage in first + rest:
        if size + len(passage.text) <= MAX_CONTEXT:
            chosen.append(passage)
            size += len(passage.text)
    # Fiches trouvées, puis contenu du site trouvé, puis le reste de la table : voir llm.format_notes.
    found_own = [p for p in chosen if p.own and p.source in sources]
    site = [p for p in chosen if not p.own]
    # Les expériences, de la plus récente à la plus ancienne, à leur place parmi le contenu du site.
    dated = iter(sorted((p for p in site if p.when), key=lambda p: p.when, reverse=True))
    site = [next(dated) if p.when else p for p in site]
    return found_own + site + [p for p in chosen if p.own and p.source not in sources]


def is_empty(question):
    """« Et en quelle année ? » : rien ne dit de quoi il s'agit."""
    return not get_stems(question) and not any(word in WHO for word in split(question))
