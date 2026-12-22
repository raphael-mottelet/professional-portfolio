// Passage de la fiche d'un projet à sa page, et retour.
// Les animations elles-mêmes (durées, courbes, images clés) sont dans
// components/pages/pages-style/project-open-animation.css : ici, on mesure seulement
// les positions de départ et d'arrivée, et on les donne au CSS dans des variables.

export const getCard = (id) => document.querySelector(`.project-card[data-project="${id}"]`);

const isReduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const STATES = ['is-opening', 'is-closing', 'is-appearing', 'is-disappearing'];

// La bulle part de la fiche : sa place, ses coins arrondis et ses couleurs.
const setCardFrame = (overlay, card) => {
  const { left, top, width, height } = card.getBoundingClientRect();
  const { borderRadius, borderTopColor, backgroundColor } = getComputedStyle(card);
  Object.entries({
    '--card-left': `${left}px`,
    '--card-top': `${top}px`,
    '--card-width': `${width}px`,
    '--card-height': `${height}px`,
    '--card-radius': borderRadius,
    '--card-border-color': borderTopColor,
    '--card-background': backgroundColor,
  }).forEach(([name, value]) => overlay.style.setProperty(name, value));
};

// Rectangle réellement occupé par une image « object-fit: contain » : elle ne doit pas se déformer en route.
const getDrawnBox = (image) => {
  const box = image.getBoundingClientRect();
  const { naturalWidth, naturalHeight } = image;
  const scale = naturalWidth ? Math.min(box.width / naturalWidth, box.height / naturalHeight) : 0;
  return { x: box.left + box.width / 2, y: box.top + box.height / 2, size: naturalWidth * scale, top: box.top, bottom: box.bottom };
};

const getTextBox = (element) => {
  const box = element.getBoundingClientRect();
  return { x: box.left + box.width / 2, y: box.top + box.height / 2, size: parseFloat(getComputedStyle(element).fontSize), top: box.top, bottom: box.bottom };
};

// Le titre et l'image de la page volent depuis ceux de la fiche : écart et rapport de taille,
// donnés au CSS dans --fly-x, --fly-y et --fly-scale. La classe is-flying les désigne.
const setFlights = (overlay, card) => {
  overlay.querySelectorAll('.is-flying').forEach(element => element.classList.remove('is-flying'));
  [
    ['title', '.project-card-open', getTextBox],
    ['image', '.project-card-image', getDrawnBox],
  ].forEach(([name, selector, measure]) => {
    const element = overlay.querySelector(`[data-fly="${name}"]`);
    const origin = card.querySelector(selector);
    if (!element || !origin) return;
    const from = measure(origin);
    const to = measure(element);
    // L'image de la page peut ne pas être encore décodée : mêmes proportions que celle de la fiche.
    if (!to.size && name === 'image' && origin.naturalWidth) {
      const box = element.getBoundingClientRect();
      to.size = origin.naturalWidth * Math.min(box.width / origin.naturalWidth, box.height / origin.naturalHeight);
    }
    const isOnScreen = to.bottom > 0 && to.top < window.innerHeight;
    if (!from.size || !to.size || !isOnScreen) return;
    element.style.setProperty('--fly-x', `${from.x - to.x}px`);
    element.style.setProperty('--fly-y', `${from.y - to.y}px`);
    element.style.setProperty('--fly-scale', from.size / to.size);
    element.classList.add('is-flying');
  });
};

const setState = (overlay, state) => {
  overlay.classList.remove(...STATES);
  overlay.classList.add(state);
};

// Une fois l'ouverture jouée, sa classe est retirée : changer d'image dans la galerie ne la relance pas.
const clearWhenDone = async (overlay, state) => {
  await Promise.all(overlay.getAnimations({ subtree: true }).map(animation => animation.finished.catch(() => {})));
  if (overlay.classList.contains(state)) overlay.classList.remove(state);
};

export const playEnter = (overlay, card) => {
  if (!card || isReduced()) {
    setState(overlay, 'is-appearing');
    clearWhenDone(overlay, 'is-appearing');
    return;
  }
  setCardFrame(overlay, card);
  setFlights(overlay, card);
  // Les éléments de la page apparaissent l'un après l'autre.
  overlay.querySelectorAll('[data-rise], .project-page-bubble:not([data-rise])').forEach((element, index) => {
    element.style.setProperty('--rise-index', index);
  });
  setState(overlay, 'is-opening');
  clearWhenDone(overlay, 'is-opening');
  // La vraie fiche s'efface : c'est la bulle qui la remplace.
  card.classList.add('is-open-in-page');
};

export const playExit = async (overlay, card) => {
  // Retirer la classe d'ouverture arrête l'ouverture si elle n'était pas finie.
  overlay.classList.remove(...STATES);
  let animated = overlay;
  if (!card || isReduced()) {
    setState(overlay, 'is-disappearing');
  } else {
    setCardFrame(overlay, card);
    setFlights(overlay, card);
    setState(overlay, 'is-closing');
    animated = overlay.querySelector('.project-overlay-bubble');
  }
  // Si l'onglet passe en arrière-plan, l'animation peut être annulée : la page se ferme quand même.
  await Promise.all(animated.getAnimations().map(animation => animation.finished.catch(() => {})));
};
