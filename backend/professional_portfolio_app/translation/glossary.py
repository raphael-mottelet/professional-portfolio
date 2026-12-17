"""Traductions fixes, utilisées avant le moteur : il se trompe souvent sur les textes très courts.

Ajouter ici les termes qui reviennent souvent. Les majuscules et les accents sont ignorés.
"""
import unicodedata

TERMS = [
    # (français, anglais)
    ('Prénom', 'First name'),
    ('Nom', 'Last name'),
    ('Âge', 'Age'),
    ('Métier', 'Job'),
    ('Lieu', 'Location'),
    ('Développement web', 'Web development'),
    ('Mission de développement web', 'Web development assignment'),
    ('Développeur web', 'Web developer'),
    ('Développeur', 'Developer'),
    ('Développeur Full-Stack', 'Full-stack developer'),
    ('Étudiant', 'Student'),
    ('Alternance', 'Work-study programme'),
    ('Stage', 'Internship'),
    ('Licence', "Bachelor's degree"),
    ('Master', "Master's degree"),
    ('Bac+2', 'Two-year degree'),
    ('Bac+3', "Bachelor's level"),
    ('Bac+5', "Master's level"),
    ('Bienvenue sur mon portfolio', 'Welcome to my portfolio'),
]


def normalize(text):
    text = unicodedata.normalize('NFD', text.strip().lower())
    return ''.join(c for c in text if not unicodedata.combining(c))


_BY_TERM = {normalize(term): pair for pair in TERMS for term in pair}
_BY_TERM[normalize('Welcome on my portfolio')] = _BY_TERM[normalize('Welcome to my portfolio')]


def lookup(text):
    """(français, anglais) ou None. Gère aussi « Libellé: valeur », dont la valeur est gardée."""
    pair = _BY_TERM.get(normalize(text))
    if pair:
        return pair
    label, separator, value = text.partition(':')
    pair = _BY_TERM.get(normalize(label))
    if separator and pair and value.strip():
        return f'{pair[0]} : {value.strip()}', f'{pair[1]}: {value.strip()}'
    return None
