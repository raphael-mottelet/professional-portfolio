// Pages vues et éléments cliqués, visibles dans l'administration. Sans cookie, et sans jamais lire ce qui est tapé.
import { sendVisits } from '../api/site-api';

let queue = [];
let timer = null;

const flush = () => {
  clearTimeout(timer);
  timer = null;
  if (!queue.length) return;
  const events = queue.splice(0, 20);
  // Un envoi perdu ne doit rien changer pour le visiteur.
  sendVisits({ events, automated: navigator.webdriver === true }).catch(() => {});
  if (queue.length) flush();
};

const add = (event) => {
  queue.push({ path: window.location.pathname, ...event });
  // Les événements rapprochés partent ensemble.
  timer ??= setTimeout(flush, 1500);
};

let firstView = true;

export const recordView = () => {
  add({ kind: 'view', referrer: firstView && document.referrer && !document.referrer.startsWith(window.location.origin) ? document.referrer : '' });
  firstView = false;
};

// Partie du site où se trouve l'élément, telle qu'affichée dans l'administration.
const ZONES = {
  '.navbar, nav': 'barre du haut',
  '.panel-item-container': 'menu',
  '.chat-container': 'agent',
  '.captcha': 'captcha',
  footer: 'pied de page',
};

const getZone = (element) => {
  const zone = Object.keys(ZONES).find(selector => element.closest(selector));
  return zone ? ZONES[zone] : element.closest('.section-container')?.id ?? '';
};

const getLabel = (element) => {
  if (element.matches('input, textarea, select')) return element.getAttribute('aria-label') || element.labels?.[0]?.textContent || element.placeholder || element.type;
  const heading = element.querySelector('h1, h2, h3, h4, [class*="title"]');
  return element.getAttribute('aria-label') || heading?.textContent || element.textContent.trim().slice(0, 120)
    || element.title || element.querySelector('img')?.alt || element.getAttribute('href') || element.className;
};

const handleClick = (e) => {
  // Le plus petit élément cliquable, sinon la carte qui le contient.
  const element = e.target.closest?.('a, button, input, textarea, [role="option"], [role="button"]') ?? e.target.closest?.('.card, .project-card, .presentation-card');
  if (element) add({ kind: 'click', element: String(getLabel(element)), category: getZone(element) });
};

export const startVisits = () => {
  const handleVisibility = () => {
    if (document.visibilityState === 'hidden') flush();
  };
  document.addEventListener('click', handleClick, true);
  document.addEventListener('visibilitychange', handleVisibility);
  return () => {
    document.removeEventListener('click', handleClick, true);
    document.removeEventListener('visibilitychange', handleVisibility);
  };
};
