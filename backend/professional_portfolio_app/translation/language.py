"""Reconnaît si un texte court est en français ou en anglais, sans modèle."""
import re

FRENCH = set("""
le la les un une des du de au aux et ou où est sont dans pour par sur avec sans sous chez que qui ce cette ces mon ma mes
son sa ses notre nos votre vos leur leurs je tu il elle nous vous ils elles ne pas plus très aussi comme afin ainsi en à
petit petite projet projets jeu site application développeur développement developpement étudiant étudiante formation
année mois mission missions gestion bonjour bienvenue école université licence entreprise conception création stage
janvier février mars avril mai juin juillet août septembre octobre novembre décembre depuis jusque
""".split())
ENGLISH = set("""
the an of and is are was were in for with by from to that which this these my his her our your their i you he she
we they not as at it its be been being have has will can small little simple based using use game website app made
developer developper development student training year years month months management hello welcome school university degree
company design internship first personal professional building build
january february march april may june july august september october november december since until
""".split())


def detect_language(text):
    """« fr », « en », ou None si rien ne permet de trancher (sigle, nom propre, date chiffrée)."""
    words = re.findall(r"[a-zà-öø-ÿœ]+", text.lower())
    french = sum(word in FRENCH for word in words) + sum(bool(re.search('[à-öø-ÿœ]', word)) for word in words)
    english = sum(word in ENGLISH for word in words)
    if french == english:
        return None
    return 'fr' if french > english else 'en'
