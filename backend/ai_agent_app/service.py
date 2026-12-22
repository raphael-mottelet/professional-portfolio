"""Chemin d'une question : filtres, recherche dans le contexte, modèle, vérification, traduction."""
import hashlib
from dataclasses import dataclass, field

from django.core.cache import cache

from professional_portfolio_app.translation import engine

from . import guard, llm
from .knowledge import collect, complete, is_empty, search
from .models import AgentQuestion, AgentSettings
from .words import normalize

MESSAGES = {
    'fr': {
        'hello': 'Bonjour ! Posez-moi une question sur mon parcours, mes projets ou mes compétences.',
        'refused': 'Je préfère rester sur ce qui me concerne : mon parcours, mes projets, mes compétences. Que voulez-vous savoir ?',
        'unknown': "Je n'ai pas cette information ici. Je peux par contre vous parler de mon parcours, de mes projets ou de mes compétences.",
        'excerpt': 'Voici ce que je peux vous dire :',
        'machine': "Je suis un agent IA : je réponds au nom de Raphaël, à partir de ce qu'il a écrit sur lui. Pour lui parler directement, passez par ses réseaux.",
        'disabled': "L'agent est désactivé pour le moment.",
    },
    'en': {
        'hello': 'Hello! Ask me a question about my background, my projects or my skills.',
        'refused': 'I would rather stick to what concerns me: my background, my projects, my skills. What would you like to know?',
        'unknown': 'I do not have that information here. I can tell you about my background, my projects or my skills, though.',
        'excerpt': 'Here is what I can tell you:',
        'machine': 'I am an AI agent: I answer on behalf of Raphaël, from what he wrote about himself. To talk to him directly, use his social networks.',
        'disabled': 'The agent is turned off for now.',
    },
}
# Derniers échanges d'un visiteur, gardés ici et non envoyés par son navigateur : il ne peut pas les falsifier.
HISTORY_SECONDS = 1800
HISTORY_LENGTH = 2


@dataclass
class Result:
    # Réponse dans chaque langue disponible : le bouton du site passe de l'une à l'autre.
    texts: dict
    outcome: str
    reason: str = ''
    # Échange dans la langue du modèle, pour la suite de la conversation.
    exchange: tuple = ()
    language: str = field(default='fr', compare=False)

    @property
    def text(self):
        return self.texts[self.language]


def fixed(message):
    return {language: MESSAGES[language][message] for language in MESSAGES}


def answer(question, language, visitor, ip=None):
    """Réponse dans les deux langues si possible, inscrite au journal avec l'adresse du visiteur."""
    options = AgentSettings.load()
    if not options.enabled:
        return fixed('disabled')
    # Par adresse IP, comme l'historique affiché : la conversation reprend après un rechargement de la page.
    key = 'agent-history:' + hashlib.sha256((ip or visitor).encode()).hexdigest()
    history = cache.get(key, {'topic': '', 'exchanges': []})
    result, topic = decide(question, language, options, history)
    if topic:
        cache.set(key, {'topic': topic, 'exchanges': [*history['exchanges'], *([result.exchange] if result.exchange else [])][-HISTORY_LENGTH:]}, HISTORY_SECONDS)
    AgentQuestion.objects.create(question=question[:300], answer=result.text, outcome=result.outcome, reason=result.reason[:120], language=language, ip=ip, translations=result.texts)
    return result.texts


def decide(question, language, options, history):
    """(résultat, sujet de la conversation). Chaque étape qui échoue mène à un refus ou à un extrait, jamais à une réponse libre."""
    def refuse(reason, message='refused'):
        return Result(fixed(message), AgentQuestion.REFUSED, reason, language=language), ''

    if guard.is_greeting(question):
        return Result(fixed('hello'), AgentQuestion.EXCERPT, 'Salutation', language=language), ''
    if guard.MACHINE.search(normalize(question)):
        return Result(fixed('machine'), AgentQuestion.EXCERPT, 'Demande si c\'est une IA', language=language), ''
    passages = collect(options, language)
    reason = guard.check_question(question, passages)
    if reason:
        return refuse(reason)

    # « Mais encore ? », « Et en quelle année ? » : c'est le sujet précédent qui compte.
    topic, exchanges = question, []
    if is_empty(question):
        if history['topic']:
            topic, exchanges = history['topic'], history['exchanges']
        elif guard.MORE.search(normalize(question)):
            topic = 'Qui es-tu ?'
    found, coverage = search(topic, passages)
    covered = bool(found) and guard.is_covered(topic, coverage)
    # Les mots de la question n'apparaissent nulle part, mais elle porte sur Raphaël : une fiche de contexte y répond
    # peut-être autrement (« Que fais-tu le week-end ? »). Le modèle les lit, et ne peut répondre qu'avec elles.
    if not covered and not (guard.is_personal(topic) and any(p.own for p in passages)):
        return refuse('Hors du contexte')

    def fall_back(reason):
        """L'extrait du contexte, seulement si l'on est sûr qu'il concerne la question."""
        if not covered:
            return refuse(f'Absent du contexte ({reason})', 'unknown')
        return Result(excerpt(found, language, options), AgentQuestion.EXCERPT, reason, language=language), topic

    key = 'agent:' + hashlib.sha256(repr((question.lower(), exchanges, topic.lower(), language, [(p.title, p.text) for p in passages])).encode()).hexdigest()
    result = cache.get(key)
    if result is None:
        try:
            result, reason = generate(question, language, options, passages, found, covered, exchanges)
        except llm.Unavailable as error:
            return fall_back(str(error))
        if result is None:
            return fall_back(reason)
        cache.set(key, result, 3600)
    return result, topic


def generate(question, language, options, passages, found, covered, exchanges):
    """(résultat, '') ou (None, raison)."""
    if language == 'fr' and engine.is_available('fr', 'en') and engine.is_available('en', 'fr'):
        # Le modèle lit et répond en anglais ; le site traduit.
        english = collect(options, 'en')
        asked = engine.translate(question, 'fr', 'en')
        text, reason = write(asked, question, exchanges, complete(found, english), covered, 'en')
        if not text:
            return None, reason
        translated = translate_checked(text, 'en', 'fr', passages)
        if translated:
            return Result({'fr': translated, 'en': text}, AgentQuestion.MODEL, reason, (asked, text)), ''
        # La traduction a abîmé un nom ou un nombre : réponse directe en français.
    text, reason = write(question, question, exchanges, complete(found, passages), covered, language)
    if not text:
        return None, reason
    return Result({language: text, **translate_answer(text, language, options)}, AgentQuestion.MODEL, reason, (question, text), language), ''


def translate_answer(text, language, options):
    """L'autre langue, si la traduction est installée et n'abîme ni nom ni nombre."""
    other = 'en' if language == 'fr' else 'fr'
    if not engine.is_available(language, other):
        return {}
    translated = translate_checked(text, language, other, collect(options, other))
    return {other: translated} if translated else {}


def translate_checked(text, source, target, passages):
    """Traduction qui garde noms et nombres, ou None.

    Les termes techniques du lexique (guard.GLOSSARY) sont mis de côté pendant la traduction. Si elle abîme encore un
    nom (« Bachelor » devenu « baccalauréat »), les noms connus du contexte le sont aussi, pour une seconde traduction.
    """
    # Les termes techniques du lexique sont toujours mis de côté.
    sheltered, terms = guard.protect_terms(text, source, target)
    translated = guard.restore_terms(engine.translate(sheltered, source, target), terms)
    if translated and guard.check_translation(text, translated, passages):
        return translated
    protected, names = guard.protect_names(sheltered, passages)
    if not names:
        return None
    translated = guard.restore_names(engine.translate(protected, source, target), names)
    translated = translated and guard.restore_terms(translated, terms)
    # Un texte rendu tel quel n'est pas une traduction.
    if not translated or translated == text or not guard.check_translation(text, translated, passages):
        return None
    return translated


def write(asked, question, exchanges, notes, covered, language):
    """(texte vérifié, raison)"""
    text = llm.ask(asked, exchanges, notes, language)
    if text is None:
        return '', "L'agent n'a pas trouvé la réponse"
    return guard.check_answer(text, notes, f'{question} {asked}' if covered else '')


def excerpt(found, language, options):
    """Le contexte tel qu'il est écrit, dans chaque langue : sûr, même sans modèle."""
    texts = {}
    for name, messages in MESSAGES.items():
        passages = found if name == language else complete(found, collect(options, name), only_found=True)
        lines = [f'• {p.title} : {p.text if len(p.text) <= 700 else p.text[:700].rsplit(" ", 1)[0] + "…"}' for p in passages[:4]]
        texts[name] = '\n'.join([messages['excerpt'], *lines])
    return texts
