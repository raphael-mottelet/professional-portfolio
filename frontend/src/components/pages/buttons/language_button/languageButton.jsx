'use client';

import React from 'react';
import { useLanguage } from '../../../../site/language';

// Même bouton que celui du panneau (toggleButton.css), avec le drapeau de la langue active en fond.
const LanguageButton = () => {
  const { language, toggleLanguage, t } = useLanguage();

  return (
    <button
      type="button"
      className={`toggle-button language-button ${language} ${language === 'en' ? 'on' : ''}`}
      onClick={toggleLanguage}
      aria-label={t.switchLanguage}
    >
      <span className="button"></span>
      <span className="tooltip">{t.languageName}</span>
    </button>
  );
};

export default LanguageButton;
