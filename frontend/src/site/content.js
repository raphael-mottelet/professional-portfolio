// Contenu du site, fourni par le serveur avec la page (layout.js) : le navigateur ne le demande pas à l'API.
let site = { refusal: 'failed' };

export const setSiteContent = (content) => {
  site = content;
};

export const getSiteContent = () => site;
