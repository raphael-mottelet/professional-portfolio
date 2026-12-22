'use client';

import React, { useEffect, useRef, useState } from 'react';
import Navbar from './navbar';
import LateralPanel from './lateral_panel';
import Footer from './footer';
import ProjectOverlay from './project-overlay';
import { Section } from './homepage';
import { fetchList } from '../../api/site-api';
import { useSectionColors } from '../../site/colors';
import { useLanguage } from '../../site/language';
import { usePanel } from './use-lateral-panel';

import ExperienceCard from './Cards/ExperienceCard';
import EducationCard from './Cards/EducationCard';
import ProjectCard from './Cards/ProjectCard';
import SocialCard from './Cards/SocialLinksCard';

const sections = {
  experience: { id: 'experience', component: ExperienceCard },
  education: { id: 'formation', component: EducationCard },
  projects: { id: 'projets', component: ProjectCard },
  social: { id: 'social', component: SocialCard },
};

// Affiche une seule section de l'accueil sur sa propre page.
function SectionPage({ name }) {
  const { t } = useLanguage();
  const { id, component } = sections[name];
  const sectionColors = useSectionColors();
  const [data, setData] = useState([]);
  const { panelVisible, handleTogglePanel, panelClass } = usePanel();
  const containerRef = useRef(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await fetchList(name);
        if (!response.ok) {
          throw new Error('Error fetching data');
        }
        setData(await response.json() || []);
      } catch (error) {
        console.error('Error fetching data:', error);
        setData([]);
      }
    };
    fetchData();
  }, [name]);

  // Sur l'accueil, les cartes apparaissent au défilement ; ici, dès que les données arrivent.
  useEffect(() => {
    containerRef.current.querySelectorAll('.card').forEach(card => card.classList.add('fade-in'));
  }, [data]);

  return (
    <div className={`homepage-container section-page ${panelClass}`} style={{ '--page-color': sectionColors[id] }} ref={containerRef}>
      <Navbar togglePanel={handleTogglePanel} isVisible={panelVisible} />
      <LateralPanel isVisible={panelVisible} />
      <div className={`content-container ${panelVisible ? '' : 'shift-left'}`}>
        <Section title={t.titles[id]} id={id} data={data} component={component} />
      </div>
      <Footer isVisible={panelVisible} />
      {name === 'projects' && <ProjectOverlay projects={data} isVisible={panelVisible} />}
    </div>
  );
}

export default SectionPage;
