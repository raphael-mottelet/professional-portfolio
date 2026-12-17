"""Mémoire de traduction : un texte de la base, et ses versions française et anglaise."""
import hashlib
import logging

from . import engine
from .glossary import lookup
from .language import detect_language

logger = logging.getLogger(__name__)

# Champs affichés sur le site et qui ont un sens à traduire (pas les noms propres ni les technologies).
FIELDS = {
    'Presentation': ['title', 'description', 'firstname', 'name', 'age', 'job'],
    'Experience': ['title', 'description'],
    'Education': ['title', 'date', 'level', 'description'],
    'Project': ['description', 'details'],
    'ProjectImage': ['caption'],
    'AgentContext': ['title', 'content'],
}

# Noms propres : seul un libellé connu (« Prénom: Raphaël ») est traduit, jamais la valeur.
LABEL_ONLY = {'firstname', 'name'}


def get_key(text):
    return hashlib.sha256(text.strip().encode()).hexdigest()


def get_texts(item):
    texts = []
    for field in FIELDS[type(item).__name__]:
        text = getattr(item, field).strip()
        if text and (field not in LABEL_ONLY or lookup(text)):
            texts.append(text)
    return texts


def compute(text):
    """(français, anglais, statut) pour un texte."""
    from professional_portfolio_app.models import Translation
    pair = lookup(text)
    if pair:
        return *pair, Translation.AUTOMATIC
    source = detect_language(text)
    if source is None:
        # Sigle, nom propre, année : identique dans les deux langues.
        return text, text, Translation.AUTOMATIC
    target = 'en' if source == 'fr' else 'fr'
    try:
        result = engine.translate(text, source, target)
    except engine.ModelMissing:
        return text, text, Translation.PENDING
    except Exception:
        # Une traduction ratée ne doit jamais empêcher d'enregistrer du contenu.
        logger.exception('Traduction impossible')
        return text, text, Translation.PENDING
    french, english = (text, result) if source == 'fr' else (result, text)
    return french, english, Translation.AUTOMATIC


def remember(texts):
    """Traduit les textes encore inconnus."""
    from professional_portfolio_app.models import Translation
    wanted = {get_key(text): text for text in texts}
    known = set(Translation.objects.filter(key__in=wanted).values_list('key', flat=True))
    for key, text in wanted.items():
        if key not in known:
            french, english, status = compute(text)
            Translation.objects.get_or_create(key=key, defaults={'source': text, 'french': french, 'english': english, 'status': status})


def update(translation):
    """Recalcule une traduction automatique."""
    translation.french, translation.english, translation.status = compute(translation.source)
    translation.save()
