import React, { useState, useEffect } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faSchool, faBriefcase, faProjectDiagram, faUsers, faBook, faRobot } from '@fortawesome/free-solid-svg-icons';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useLanguage } from '../../site/language';

const sections = ['presentation', 'experience', 'formation', 'projets', 'social'];

const sectionIcons = {
  presentation: faBook,
  experience: faBriefcase,
  formation: faSchool,
  projets: faProjectDiagram,
  social: faUsers,
};

const LateralPanel = ({ isVisible, activeColor }) => {
  const [activeSection, setActiveSection] = useState('');
  const [visibleText, setVisibleText] = useState(null);
  const { t } = useLanguage();
  const pathname = usePathname();

  useEffect(() => {
    const handleScroll = () => {
      let currentSection = '';
      sections.forEach(section => {
        const element = document.getElementById(section);
        if (element) {
          const rect = element.getBoundingClientRect();
          if (rect.top <= window.innerHeight / 2 && rect.bottom >= window.innerHeight / 2) {
            currentSection = section;
          }
        }
      });
      setActiveSection(currentSection);
    };

    if (pathname === '/') {
      window.addEventListener('scroll', handleScroll);
      return () => window.removeEventListener('scroll', handleScroll);
    }
  }, [pathname]);

  const toggleTextVisibility = (index) => {
    setVisibleText(visibleText === index ? null : index);
  };

  // Le fond du panneau glisse, et les mêmes boutons se déplacent entre la barre du haut et le panneau.
  // --i est leur rang : il sert au CSS à calculer leur position dans les deux dispositions.
  return (
    <>
      <div className={`lateral-panel ${!isVisible ? 'hidden' : 'visible'}`}></div>
      <div className={`panel-item-container ${!isVisible ? 'hidden' : 'visible'}`}>
        {sections.map((section, index) => {
          const label = t.nav[section];
          return (
            <Link key={section} href={`/${section === 'presentation' ? '' : `#${section}`}`} scroll={false}>
              <button
                className={`panel-item ${activeSection === section ? 'active' : ''}`}
                style={{ '--i': index }}
                title={isVisible ? undefined : label}
                aria-label={label}
                onClick={(e) => {
                  if (pathname !== '/') {
                    e.preventDefault();
                    window.location.href = `/#${section}`;
                  } else {
                    document.getElementById(section).scrollIntoView({ behavior: 'smooth' });
                  }
                  toggleTextVisibility(index);
                }}
              >
                <FontAwesomeIcon icon={sectionIcons[section]} className="icon" />
                <span className={`text ${visibleText === index ? 'visible' : 'hidden'}`}>{label}</span>
                {activeSection === section && (
                  <span className="dot"></span>
                )}
              </button>
            </Link>
          );
        })}
        <Link href="/agent">
          <button
            className="panel-item agent"
            style={{ '--i': sections.length }}
            title={isVisible ? undefined : t.nav.agent}
            aria-label={t.nav.agent}
            onClick={() => toggleTextVisibility(sections.length)}
          >
            {/* Centre de l'ondulation qui signale l'agent (lateral_panel.css). */}
            <span className="agent-ripple" aria-hidden="true"><FontAwesomeIcon icon={faRobot} className="icon" /></span>
            <span className={`text ${visibleText === sections.length ? 'visible' : 'hidden'}`}>{t.nav.agent}</span>
          </button>
        </Link>
      </div>
    </>
  );
};

export default LateralPanel;
