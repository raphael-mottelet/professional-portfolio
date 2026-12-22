'use client';

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

// Textes de l'interface. Le contenu de la base est traduit par le backend (champ translations).
const texts = {
  fr: {
    home: 'Accueil',
    search: 'Rechercher...',
    searchEmpty: 'Aucun résultat pour',
    searchSection: 'Section',
    searchPage: 'Page',
    panelOn: 'Panneau activé',
    panelOff: 'Panneau désactivé',
    languageName: 'Français',
    switchLanguage: 'Passer le site en anglais',
    nav: { presentation: 'Présentation', experience: 'Expérience', formation: 'Formation', projets: 'Projets', social: 'Social', agent: 'Agent' },
    titles: { experience: 'Mon expérience', formation: 'Formation', projets: 'Mes projets', social: 'Réseaux sociaux' },
    status: { ongoing: 'En cours', terminated: 'Terminé' },
    location: 'Lieu :',
    clickMe: 'cliquez-moi',
    tapMe: 'Touchez pour ouvrir',
    cvFrench: 'CV en français',
    cvEnglish: 'English resume',
    filters: { label: 'Filtrer les projets', deployed: 'Déployé', git_repo: 'Repo Git', personal: 'Personnel', company: 'Entreprise', empty: 'Aucun projet ne correspond à ces filtres.' },
    rights: 'Tous droits réservés.',
    legalNotice: 'Mentions légales et CGU',
    project: {
      close: 'Retour aux projets',
      github: 'Voir le code sur GitHub',
      missing: "Ce projet n'est pas disponible.",
      enlarge: "Agrandir l'image",
      closeImage: "Fermer l'image",
      fullSize: 'Voir en taille réelle',
      previous: 'Image précédente',
      next: 'Image suivante',
      kinds: { preview: 'Aperçu', diagram: 'Diagramme', architecture: 'Architecture' },
    },
    agentTitle: 'Posez-moi vos questions',
    agentDescription: "Basé sur un modèle d'IA générative léger, ce petit agent IA a pour rôle d'émuler ma personne pour que vous puissiez poser les questions que vous souhaitez, à n'importe quel moment. Il dispose d'un contexte strict, de manière à ne pas sortir de son rôle. Comme toute IA, il peut se tromper. Le modèle est hébergé localement, il peut mettre une à deux minute à répondre selon la complexité de la question.",
    agentPlaceholder: 'Tapez votre message...',
    agentThinking: 'Je réfléchis...',
    agentErrors: {
      captcha: 'Cochez « Je ne suis pas un robot » pour me poser une question.',
      blocked: "L'accès à l'agent est refusé depuis votre connexion.",
      tooMany: 'Vous avez posé beaucoup de questions. Réessayez un peu plus tard.',
      failed: "Je n'arrive pas à répondre pour le moment. Réessayez dans un instant.",
    },
    captcha: {
      title: 'Petite vérification',
      description: 'Elle protège le site contre les robots. Rien ne quitte ce site.',
      label: 'Je ne suis pas un robot',
      ready: '',
      checking: 'Vérification en cours...',
      done: 'Merci, vous pouvez continuer.',
      failed: 'La vérification a échoué. Cochez à nouveau la case.',
      cancel: 'Annuler',
    },
    send: 'Envoyer',
  },
  en: {
    home: 'Home',
    search: 'Search...',
    searchEmpty: 'No results for',
    searchSection: 'Section',
    searchPage: 'Page',
    panelOn: 'Panel on',
    panelOff: 'Panel off',
    languageName: 'English',
    switchLanguage: 'Switch the site to French',
    nav: { presentation: 'About', experience: 'Experience', formation: 'Education', projets: 'Projects', social: 'Social', agent: 'Agent' },
    titles: { experience: 'My experience', formation: 'Education', projets: 'My projects', social: 'Social networks' },
    status: { ongoing: 'Ongoing', terminated: 'Completed' },
    location: 'Location:',
    clickMe: 'click me',
    tapMe: 'Tap to open',
    cvFrench: 'CV en français',
    cvEnglish: 'English resume',
    filters: { label: 'Filter projects', deployed: 'Deployed', git_repo: 'Git repo', personal: 'Personal', company: 'Company', empty: 'No project matches these filters.' },
    rights: 'All rights reserved.',
    legalNotice: 'Legal notice and terms',
    project: {
      close: 'Back to projects',
      github: 'See the code on GitHub',
      missing: 'This project is not available.',
      enlarge: 'Enlarge the image',
      closeImage: 'Close the image',
      fullSize: 'View full size',
      previous: 'Previous image',
      next: 'Next image',
      kinds: { preview: 'Preview', diagram: 'Diagram', architecture: 'Architecture' },
    },
    agentTitle: 'Ask me anything about my work',
    agentDescription: 'Based on a lightweight generative AI model, this small AI agent speaks on my behalf, so you can ask any question you like, at any time. It has a strict context, so that it never steps out of its role. Like any AI, it can make mistakes. I have self hosted this model, so it might takes from 1 to 2 minutes for it to respond depending on question complexity.',
    agentPlaceholder: 'Type your message...',
    agentThinking: 'Thinking...',
    agentErrors: {
      captcha: 'Tick "I am not a robot" to ask me a question.',
      blocked: 'Access to the agent is refused from your connection.',
      tooMany: 'You have asked a lot of questions. Please try again a little later.',
      failed: 'I cannot answer right now. Please try again in a moment.',
    },
    captcha: {
      title: 'Quick check',
      description: 'It protects the site against robots. Nothing leaves this site.',
      label: 'I am not a robot',
      ready: '',
      checking: 'Checking...',
      done: 'Thank you, you can continue.',
      failed: 'The check failed. Tick the box again.',
      cancel: 'Cancel',
    },
    send: 'Send',
  },
};

// Noms d'une section dans toutes les langues, pour la recherche.
export const getSectionNames = (section) => Object.values(texts).flatMap(t => [t.nav[section], t.titles[section]]).filter(Boolean);

const DEFAULT_LANGUAGE = 'fr';
const STORAGE_KEY = 'language';

const LanguageContext = createContext(null);

export const LanguageProvider = ({ children }) => {
  // Toujours en français au premier affichage, puis le choix du visiteur s'il en a fait un.
  const [language, setLanguage] = useState(DEFAULT_LANGUAGE);

  useEffect(() => {
    try {
      if (localStorage.getItem(STORAGE_KEY) === 'en') setLanguage('en');
    } catch {
      // Stockage désactivé dans le navigateur : le site reste en français.
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  const toggleLanguage = useCallback(() => {
    const next = language === 'fr' ? 'en' : 'fr';
    setLanguage(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // Le choix ne sera pas retenu à la prochaine visite.
    }
  }, [language]);

  const t = texts[language];

  // Remplace les textes d'un élément de la base par leur version dans la langue choisie.
  const localize = useCallback((item) => ({
    ...item,
    ...item.translations?.[language],
    ...(item.status && { status: texts[language].status[item.status] ?? item.status }),
  }), [language]);

  const value = useMemo(() => ({ language, toggleLanguage, t, localize }), [language, toggleLanguage, t, localize]);

  return (
    <LanguageContext.Provider value={value}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => useContext(LanguageContext);
