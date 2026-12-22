'use client';

import React from 'react';
import Navbar from './navbar';
import LateralPanel from './lateral_panel';
import Footer from './footer';
import { useLanguage } from '../../site/language';
import { usePanel } from './use-lateral-panel';
import { CONTACT_EMAIL, LEGAL_NOTICE, SOURCE_CODE_URL } from '../../site/legal-notice-texts';

// L'adresse de contact et le lien du code source deviennent cliquables, où qu'ils soient dans le texte.
const LINKS = {
  [CONTACT_EMAIL]: { href: `mailto:${CONTACT_EMAIL}`, className: 'legal-notice-email' },
  [SOURCE_CODE_URL]: { href: SOURCE_CODE_URL, className: 'legal-notice-link', target: '_blank', rel: 'noopener noreferrer' },
};
const PATTERN = new RegExp(`(${Object.keys(LINKS).map((key) => key.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')).join('|')})`);

const withLinks = (text) => text.split(PATTERN).map((part, index) => {
  const link = LINKS[part];
  return link ? <a key={index} {...link}>{part}</a> : part;
});

const LegalNotice = () => {
  const { language } = useLanguage();
  const { panelVisible, handleTogglePanel, panelClass } = usePanel();
  const texts = LEGAL_NOTICE[language];

  return (
    <div className={`legal-notice-page ${panelClass}`}>
      <Navbar togglePanel={handleTogglePanel} isVisible={panelVisible} />
      <LateralPanel isVisible={panelVisible} />
      <div className={`content-container ${panelVisible ? 'panel-visible' : 'panel-hidden'}`}>
        <article className="legal-notice" lang={language}>
          <h1>{texts.title}</h1>
          <p className="legal-notice-updated">{texts.updated}</p>
          {texts.sections.map((section) => (
            <section key={section.title}>
              <h2>{section.title}</h2>
              {section.paragraphs?.map((paragraph) => <p key={paragraph}>{withLinks(paragraph)}</p>)}
              {section.items && (
                <ul>
                  {section.items.map((item) => <li key={item}>{withLinks(item)}</li>)}
                </ul>
              )}
            </section>
          ))}
        </article>
      </div>
      <Footer isVisible={panelVisible} />
    </div>
  );
};

export default LegalNotice;
