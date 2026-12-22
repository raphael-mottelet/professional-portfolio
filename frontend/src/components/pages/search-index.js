// Recherche locale : tout se passe dans le navigateur, sur le contenu déjà fourni par le backend.
import { fetchList } from '../../api/site-api';
import { getSectionNames } from '../../site/language';

// Section de l'accueil où s'affiche chaque liste.
const SECTIONS = {
  presentation: 'presentation',
  experience: 'experience',
  education: 'formation',
  projects: 'projets',
  social: 'social',
};

// --- Contenu : donné par l'accueil s'il l'a chargé, sinon demandé à la première recherche.
let content = null;
let pending = null;

export const setSearchContent = (lists) => {
  content = lists;
};

export const loadSearchContent = async () => {
  if (content) return content;
  pending ??= Promise.all(Object.keys(SECTIONS).map(async (name) => {
    const response = await fetchList(name);
    if (!response.ok) throw new Error('Error fetching data');
    return [name, await response.json() || []];
  })).then(Object.fromEntries);
  try {
    content = await pending;
    return content;
  } finally {
    pending = null;
  }
};

// --- Texte : sans accents ni majuscules, en gardant la même longueur pour pouvoir surligner.
export const normalize = (text) => Array.from(String(text), c => (c.normalize('NFD')[0] ?? c).toLowerCase()[0] ?? c).join('');

const getWords = (text) => normalize(text).match(/[\p{L}\p{N}+#]+/gu) ?? [];

// Vrai si les deux mots ne diffèrent que d'une lettre (ajoutée, oubliée, changée ou inversée).
const isTypo = (a, b) => {
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0;
  while (i < a.length && a[i] === b[i]) i++;
  const restA = a.slice(i);
  const restB = b.slice(i);
  return restA.slice(1) === restB.slice(1) || restA.slice(1) === restB || restA === restB.slice(1)
    || (restA[0] === restB[1] && restA[1] === restB[0] && restA.slice(2) === restB.slice(2));
};

// --- Index : une entrée par page, section ou fiche, dans la langue affichée.
// Les champs de l'autre langue servent aussi à trouver, mais ne sont pas montrés.
const FIELDS = {
  presentation: { title: 'title', details: ['firstname', 'name', 'job', 'age', 'description'] },
  experience: { title: 'title', details: ['location', 'description', 'date', 'status'] },
  education: { title: 'title', details: ['level', 'location', 'description', 'date', 'status'] },
  projects: { title: 'name', details: ['techs', 'description', 'details'] },
  social: { title: 'name', details: [] },
};

export const buildIndex = (lists, { t, localize }) => {
  const entries = Object.values(SECTIONS).map(section => ({
    key: section,
    section,
    title: t.titles[section] ?? t.nav[section],
    category: t.searchSection,
    details: [],
    hidden: [section, ...getSectionNames(section)],
  }));
  entries.push({ key: 'agent', section: 'agent', page: '/agent', title: t.nav.agent, category: t.searchPage, details: [t.agentDescription], hidden: ['ia', 'ai', 'chat'] });

  Object.entries(FIELDS).forEach(([name, { title, details }]) => {
    (lists?.[name] ?? []).forEach(raw => {
      const item = localize(raw);
      const versions = [raw, raw.translations?.fr, raw.translations?.en].filter(Boolean);
      entries.push({
        key: `${SECTIONS[name]}-${raw.id}`,
        section: SECTIONS[name],
        id: raw.id,
        title: item[title] ?? '',
        category: t.nav[SECTIONS[name]],
        details: details.map(field => item[field]).filter(Boolean),
        hidden: versions.flatMap(version => [title, ...details].map(field => version[field])).filter(Boolean),
      });
    });
  });

  return entries.map(entry => ({
    ...entry,
    titleText: normalize(entry.title),
    titleWords: getWords(entry.title),
    words: [entry.title, ...entry.details, ...entry.hidden].flatMap(getWords),
    text: normalize([entry.title, ...entry.details, ...entry.hidden].join(' \n ')),
  }));
};

// --- Recherche : tous les mots tapés doivent être trouvés ; le titre compte plus que le reste.
const scoreWord = (entry, word, typos) => {
  if (entry.titleWords.some(w => w === word)) return 6;
  if (entry.titleWords.some(w => w.startsWith(word))) return 5;
  if (entry.titleText.includes(word)) return 4;
  if (entry.words.some(w => w.startsWith(word))) return 3;
  // Au milieu d'un mot : seulement à partir de trois lettres, pour éviter le bruit.
  if (word.length > 2 && entry.text.includes(word)) return 2;
  if (typos && word.length > 3 && entry.words.some(w => isTypo(word, w) || isTypo(word, w.slice(0, word.length)))) return 1;
  return 0;
};

export const search = (index, query, limit = 8) => {
  const words = getWords(query);
  if (!words.length) return [];
  const run = (typos) => index
    .map(entry => {
      const scores = words.map(word => scoreWord(entry, word, typos));
      if (scores.includes(0)) return null;
      const bonus = entry.titleText.startsWith(normalize(query).trim()) ? 4 : 0;
      return { entry, score: scores.reduce((a, b) => a + b, 0) / words.length + bonus };
    })
    .filter(Boolean)
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map(({ entry }) => entry);
  const exact = run(false);
  return exact.length ? exact : run(true);
};

// --- Complétion : la fin la plus probable de ce qui est tapé, tirée du contenu du site.
export const complete = (results, query) => {
  const typed = normalize(query);
  if (typed.trim().length < 2) return '';
  const title = results.find(entry => entry.titleText.startsWith(typed) && entry.titleText !== typed);
  if (title) return title.title.slice(query.length);
  const last = typed.match(/[\p{L}\p{N}+#]+$/u)?.[0];
  if (!last || last.length < 2) return '';
  for (const entry of results) {
    for (const text of [entry.title, ...entry.details]) {
      const word = (text.match(/[\p{L}\p{N}+#]+/gu) ?? []).find(w => w.length > last.length && normalize(w).startsWith(last));
      if (word) return word.slice(last.length);
    }
  }
  return '';
};

// Morceaux d'un texte, avec ceux qui correspondent à la recherche.
export const highlight = (text, query) => {
  const normalized = normalize(text);
  const marks = new Array(text.length).fill(false);
  getWords(query).forEach(word => {
    for (let i = normalized.indexOf(word); i !== -1; i = normalized.indexOf(word, i + word.length)) {
      const startsWord = i === 0 || !/[\p{L}\p{N}]/u.test(normalized[i - 1]);
      if (startsWord || word.length > 2) marks.fill(true, i, i + word.length);
    }
  });
  const parts = [];
  for (let i = 0; i < text.length; i++) {
    if (i && marks[i] === marks[i - 1]) parts[parts.length - 1].text += text[i];
    else parts.push({ text: text[i], match: marks[i] });
  }
  return parts;
};

// Extrait du premier détail qui correspond, sinon du premier détail.
export const getExcerpt = (entry, query, length = 70) => {
  const words = getWords(query);
  const detail = entry.details.find(text => words.some(word => normalize(text).includes(word))) ?? entry.details[0] ?? '';
  const text = detail.replace(/\s+/g, ' ');
  const position = Math.max(0, ...words.map(word => normalize(text).indexOf(word)));
  const start = text.length > length && position > length / 2 ? text.lastIndexOf(' ', position - 20) + 1 : 0;
  return `${start ? '…' : ''}${text.slice(start, start + length)}${start + length < text.length ? '…' : ''}`;
};

// --- Aller jusqu'au résultat sur l'accueil, puis le signaler.
const findTarget = (key) => {
  const [section, id] = key.split('-');
  const container = document.getElementById(section);
  if (!container || !id) return container;
  const name = Object.keys(SECTIONS).find(n => SECTIONS[n] === section);
  const position = (content?.[name] ?? []).findIndex(item => String(item.id) === id);
  const card = container.querySelector('.card-container')?.children[position];
  if (!card) return container;
  return card.querySelector('.timeline-item') ?? (section === 'presentation' ? card.querySelector('.presentation-text .presentation-card-description') : null) ?? card;
};

export const goTo = (key, behavior = 'smooth') => {
  const target = findTarget(key);
  if (!target) return;
  const isCard = key.includes('-');
  target.scrollIntoView({ behavior, block: isCard && target.offsetHeight < window.innerHeight * 0.8 ? 'center' : 'start' });
  if (!isCard) return;
  // Le cadre est dessiné par .search-highlight, dans pages-style/search.css.
  const flash = () => {
    target.classList.remove('search-highlight');
    void target.offsetWidth;
    target.classList.add('search-highlight');
    const handleEnd = (event) => {
      if (event.animationName !== 'search-highlight') return;
      target.classList.remove('search-highlight');
      target.removeEventListener('animationend', handleEnd);
    };
    target.addEventListener('animationend', handleEnd);
  };
  // Attend la fin du défilement ; certains navigateurs ne la signalent pas.
  let done = false;
  const once = () => {
    if (done) return;
    done = true;
    flash();
  };
  window.addEventListener('scrollend', once, { once: true });
  setTimeout(once, 1500);
};
