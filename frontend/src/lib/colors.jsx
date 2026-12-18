'use client';

import { createContext, useContext, useMemo } from 'react';

// Couleurs d'origine, utilisées tant que l'administration n'en donne pas d'autres.
const DEFAULTS = {
  presentation: '#80c77a',
  experience: '#80c77a',
  formation: '#00d49e',
  projets: '#b8a9c9',
  social: '#f6e58d',
};

const ColorsContext = createContext(DEFAULTS);

// colors : choix faits dans l'administration (« Couleurs du site »), fournis avec la page.
export const ColorsProvider = ({ colors, children }) => {
  const value = useMemo(() => ({ ...DEFAULTS, ...colors, isExperienceFixed: Boolean(colors.experience) }), [colors]);
  return <ColorsContext.Provider value={value}>{children}</ColorsContext.Provider>;
};

export const useSectionColors = () => useContext(ColorsContext);

// Après la photo, le fond part de sa teinte. Les expériences la gardent, sauf si une couleur leur est donnée.
export const withTone = (colors, tone) => ({
  ...colors,
  presentation: tone,
  experience: colors.isExperienceFixed ? colors.experience : tone,
});
