// Mentions légales, conditions d'utilisation et données personnelles, page /mentions-legales.
// À tenir à jour si le site collecte d'autres données ou change d'hébergeur.
export const CONTACT_EMAIL = 'mottelet.dev@proton.me';
export const SOURCE_CODE_URL = 'https://github.com/raphael-mottelet/professional-portfolio';

export const LEGAL_NOTICE = {
  fr: {
    title: 'Mentions légales et conditions d\'utilisation',
    updated: 'Dernière mise à jour : 22 décembre 2026',
    sections: [
      {
        title: 'Éditeur',
        paragraphs: [
          'Ce site est le portfolio personnel de Raphaël Mottelet.',
          `Contact : ${CONTACT_EMAIL}`,
        ],
      },
      {
        title: 'Hébergement',
        paragraphs: [
          'OVH SAS, 2 rue Kellermann, 59100 Roubaix, France.',
        ],
      },
      {
        title: 'Conditions d\'utilisation',
        items: [
          'Le site est libre d\'accès et gratuit.',
          'L\'agent IA répond automatiquement et peut se tromper : ses réponses n\'engagent pas Raphaël Mottelet.',
          'Les usages abusifs (robots, tentatives de détourner l\'agent) peuvent être bloqués.',
          `Le code source est disponible sur GitHub : ${SOURCE_CODE_URL}. Les textes et photos du site restent la propriété de Raphaël Mottelet.`,
        ],
      },
      {
        title: 'Données personnelles',
        paragraphs: [
          'Pour faire fonctionner et protéger le site, il enregistre votre adresse IP, votre navigateur, les pages vues, les clics, et vos échanges avec l\'agent IA.',
          'Vos derniers échanges avec l\'agent sont réaffichés quand vous revenez depuis la même adresse IP : sur un réseau partagé, d\'autres personnes peuvent les voir.',
          'Tout reste sur le serveur du site : aucun service extérieur, aucun cookie, aucune publicité. Les données sont supprimées automatiquement au bout de 3 mois.',
          `Pour consulter ou supprimer vos données, écrivez à ${CONTACT_EMAIL} en indiquant votre adresse IP et la date de votre visite. Vous pouvez aussi saisir la CNIL (cnil.fr).`,
        ],
      },
    ],
  },
  en: {
    title: 'Legal notice and terms of use',
    updated: 'Last updated: December 22, 2026',
    sections: [
      {
        title: 'Publisher',
        paragraphs: [
          'This site is the personal portfolio of Raphaël Mottelet.',
          `Contact: ${CONTACT_EMAIL}`,
        ],
      },
      {
        title: 'Hosting',
        paragraphs: [
          'OVH SAS, 2 rue Kellermann, 59100 Roubaix, France.',
        ],
      },
      {
        title: 'Terms of use',
        items: [
          'The site is free and open to everyone.',
          'The AI agent answers automatically and can make mistakes: its answers do not commit Raphaël Mottelet.',
          'Abusive use (bots, attempts to divert the agent) may be blocked.',
          `The source code is available on GitHub: ${SOURCE_CODE_URL}. The texts and photos of the site remain the property of Raphaël Mottelet.`,
        ],
      },
      {
        title: 'Personal data',
        paragraphs: [
          'To run and protect the site, it records your IP address, your browser, the pages you view, your clicks and your exchanges with the AI agent.',
          'Your latest exchanges with the agent are shown again when you come back from the same IP address: on a shared network, other people may see them.',
          'Everything stays on the site\'s own server: no outside service, no cookies, no advertising. The data is deleted automatically after 3 months.',
          `To see or delete your data, write to ${CONTACT_EMAIL} with your IP address and the date of your visit. You can also contact the CNIL, the French data protection authority (cnil.fr).`,
        ],
      },
    ],
  },
};
