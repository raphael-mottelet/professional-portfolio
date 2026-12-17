// Passage de la fiche d'un projet à sa page, et retour. Même ressort que l'agrandissement des fiches au survol.
const SPRING = 'linear(0, 0.024 16%, 0.07 24%, 0.134 32%, 0.298 40%, 0.522 48%, 0.7 56%, 0.822 64%, 0.904 72%, 0.956 80%, 0.986 88%, 1)';
const DURATION = 750;

export const getCard = (id) => document.querySelector(`.project-card[data-project="${id}"]`);

const getEasing = () => (CSS.supports('transition-timing-function', SPRING) ? SPRING : 'ease-in-out');
const isReduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

// La bulle, aux dimensions de la fiche puis de l'écran.
const getCardFrame = (card) => {
  const { left, top, width, height } = card.getBoundingClientRect();
  const { borderRadius, borderTopColor } = getComputedStyle(card);
  return { left: `${left}px`, top: `${top}px`, width: `${width}px`, height: `${height}px`, borderRadius, borderColor: borderTopColor };
};

const getFullFrame = (bubble) => {
  const { backgroundColor } = getComputedStyle(bubble);
  return { left: '0px', top: '0px', width: `${bubble.parentElement.clientWidth}px`, height: `${bubble.parentElement.clientHeight}px`, borderRadius: '0px', borderColor: backgroundColor };
};

// La fiche laisse voir le fond de la page ; la bulle devient opaque dès le départ, pour cacher ce qu'elle recouvre.
const getColorSteps = (bubble, card) => [
  { backgroundColor: getComputedStyle(card).backgroundColor, offset: 0 },
  { backgroundColor: '#ffffff', offset: 0.15 },
  { backgroundColor: getComputedStyle(bubble).backgroundColor, offset: 1 },
];

const GALLERY_DETAILS = '.gallery-thumbs, .gallery-caption, .gallery-arrow';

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

// Position de l'élément de la page pour qu'il se superpose exactement à celui de la fiche.
const getFlights = (overlay, card) => [
  ['title', '.project-card-open', getTextBox],
  ['image', '.project-card-image', getDrawnBox],
].flatMap(([name, selector, measure]) => {
  const element = overlay.querySelector(`[data-fly="${name}"]`);
  const origin = card.querySelector(selector);
  if (!element || !origin) return [];
  const from = measure(origin);
  const to = measure(element);
  // L'image de la page peut ne pas être encore décodée : mêmes proportions que celle de la fiche.
  if (!to.size && name === 'image' && origin.naturalWidth) {
    const box = element.getBoundingClientRect();
    to.size = origin.naturalWidth * Math.min(box.width / origin.naturalWidth, box.height / origin.naturalHeight);
  }
  const isOnScreen = to.bottom > 0 && to.top < window.innerHeight;
  if (!from.size || !to.size || !isOnScreen) return [];
  return [{ element, transform: `translate(${from.x - to.x}px, ${from.y - to.y}px) scale(${from.size / to.size})` }];
});

const stop = (overlay) => overlay.getAnimations({ subtree: true }).forEach(animation => animation.cancel());

export const playEnter = (overlay, card) => {
  const fades = [...overlay.querySelectorAll('[data-rise], .project-page-bubble:not([data-rise])')];
  if (!card || isReduced()) {
    overlay.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200 });
    return;
  }
  const bubble = overlay.querySelector('.project-overlay-bubble');
  const easing = getEasing();
  bubble.animate([getCardFrame(card), getFullFrame(bubble)], { duration: DURATION, easing });
  bubble.animate(getColorSteps(bubble, card), { duration: DURATION, easing: 'ease-in-out' });
  overlay.querySelectorAll(GALLERY_DETAILS).forEach(element => {
    element.animate([{ opacity: 0 }, {}], { duration: 400, delay: DURATION * 0.8, easing: 'ease-in-out', fill: 'backwards' });
  });
  getFlights(overlay, card).forEach(({ element, transform }) => {
    element.animate([{ transform }, { transform: 'none' }], { duration: DURATION, easing });
  });
  // Le fond de la galerie apparaît sans bouger, pour ne pas entraîner l'image qui vole.
  fades.forEach((element, i) => {
    if (element.querySelector('[data-fly]')) {
      element.animate([{ backgroundColor: 'transparent', borderColor: 'transparent' }, {}], { duration: 400, delay: DURATION * 0.6, easing: 'ease-in-out', fill: 'backwards' });
      return;
    }
    // Même apparition que les autres fiches du site : elles montent en s'éclaircissant.
    element.animate([{ opacity: 0, transform: 'translateY(20px)' }, { opacity: 1, transform: 'none' }], { duration: 500, delay: DURATION * 0.5 + i * 70, easing: 'ease-in-out', fill: 'backwards' });
  });
  // La vraie fiche s'efface : c'est la bulle qui la remplace.
  card.style.visibility = 'hidden';
};

export const playExit = async (overlay, card) => {
  const timing = { duration: DURATION * 0.85, easing: getEasing(), fill: 'forwards' };
  stop(overlay);
  overlay.style.pointerEvents = 'none';
  let last;
  if (!card || isReduced()) {
    last = overlay.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, fill: 'forwards' });
  } else {
    const bubble = overlay.querySelector('.project-overlay-bubble');
    const flights = getFlights(overlay, card);
    const flying = flights.map(({ element }) => element);
    overlay.querySelectorAll(`[data-rise], ${GALLERY_DETAILS}, .project-page-bubble, [data-fly], .gallery-main img`).forEach(element => {
      if (flying.includes(element)) return;
      const keepsFlight = flying.some(item => element.contains(item));
      element.animate(
        keepsFlight ? [{}, { backgroundColor: 'transparent', borderColor: 'transparent', boxShadow: 'none' }] : [{ opacity: 1 }, { opacity: 0 }],
        { duration: 200, easing: 'ease-out', fill: 'forwards' },
      );
    });
    flights.forEach(({ element, transform }) => element.animate([{ transform: 'none' }, { transform }], timing));
    bubble.animate(getColorSteps(bubble, card), { ...timing, easing: 'ease-in-out', direction: 'reverse' });
    last = bubble.animate([getFullFrame(bubble), getCardFrame(card)], timing);
  }
  // Si l'onglet passe en arrière-plan, l'animation peut être annulée : la page se ferme quand même.
  await last.finished.catch(() => {});
};
