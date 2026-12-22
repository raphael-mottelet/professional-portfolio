// Laissez-passer obtenu en réussissant le captcha. Gardé le temps de la visite, jamais sous forme de cookie.
const STORAGE_KEY = 'captcha-pass';
let pass = null;
let opener = null;
let pending = null;

export const getPass = () => {
  if (pass === null) {
    try {
      pass = sessionStorage.getItem(STORAGE_KEY) ?? '';
    } catch {
      pass = '';
    }
  }
  return pass;
};

export const setPass = (value) => {
  pass = value;
  try {
    sessionStorage.setItem(STORAGE_KEY, value);
  } catch {
    // Le captcha sera redemandé au prochain chargement.
  }
};

// La fenêtre du captcha (captcha.jsx) se déclare ici quand elle est affichée.
export const registerCaptcha = (open) => {
  opener = open;
  return () => {
    opener = null;
  };
};

// Ouvre la fenêtre ; vrai quand le captcha est réussi, faux si le visiteur la ferme.
export const requestCaptcha = () => {
  pending ??= new Promise(resolve => (opener ? opener(resolve) : resolve(false))).finally(() => {
    pending = null;
  });
  return pending;
};

export const solve = (challenge) => new Promise((resolve, reject) => {
  const worker = new Worker('/captcha-worker.js');
  const end = (callback) => (value) => {
    worker.terminate();
    callback(value);
  };
  worker.onmessage = end(({ data }) => (data === null ? reject(new Error('Captcha introuvable')) : resolve(data)));
  worker.onerror = end(reject);
  worker.postMessage(challenge);
});
