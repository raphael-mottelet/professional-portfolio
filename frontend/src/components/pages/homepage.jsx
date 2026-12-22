'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import Navbar from './navbar';
import LateralPanel from './lateral_panel';
import { fetchList } from '../../api/site-api';
import { useSectionColors, withTone } from '../../site/colors';
import { useLanguage } from '../../site/language';
import { goTo, setSearchContent } from './search-index';
import { usePanel } from './use-lateral-panel';

import ExperienceCard from './Cards/ExperienceCard';
import PresentationCard from './Cards/PresentationCard';
import EducationCard from './Cards/EducationCard';
import ProjectCard from './Cards/ProjectCard';
import ProjectFilters from './Cards/ProjectFilters';
import SocialCard from './Cards/SocialLinksCard';
import Footer from './footer';
import ProjectOverlay from './project-overlay';

function Homepage() {
  const { t } = useLanguage();
  const sectionColors = useSectionColors();
  const [experiences, setExperiences] = useState([]);
  const [education, setEducation] = useState([]);
  const [projects, setProjects] = useState([]);
  const [social, setSocial] = useState([]);
  const [presentation, setPresentation] = useState([]);
  const [backgroundColor, setBackgroundColor] = useState(sectionColors['presentation']);
  const { panelVisible, handleTogglePanel, panelClass } = usePanel();
  const [loaded, setLoaded] = useState(false);
  const containerRef = useRef(null);
  // Couleurs des sections ; la présentation et la suivante suivent la teinte des photos.
  const colorsRef = useRef(sectionColors);
  const hasBackground = presentation.some(item => item.photos?.length);

  useEffect(() => {
    fetchData();
    window.addEventListener('scroll', handleScroll);
    return () => {
      window.removeEventListener('scroll', handleScroll);
    };
  }, []);

  const fetchData = async () => {
    try {
      const presentationResponse = await fetchList('presentation');
      const experienceResponse = await fetchList('experience');
      const educationResponse = await fetchList('education');
      const projectsResponse = await fetchList('projects');
      const socialResponse = await fetchList('social');

      if (!presentationResponse.ok || !experienceResponse.ok || !educationResponse.ok || !projectsResponse.ok || !socialResponse.ok) {
        throw new Error('Error fetching data');
      }

      const lists = {
        presentation: await presentationResponse.json() || [],
        experience: await experienceResponse.json() || [],
        education: await educationResponse.json() || [],
        projects: await projectsResponse.json() || [],
        social: await socialResponse.json() || [],
      };
      setPresentation(lists.presentation);
      setExperiences(lists.experience);
      setEducation(lists.education);
      setProjects(lists.projects);
      setSocial(lists.social);
      // La recherche réutilise ce qui vient d'être chargé.
      setSearchContent(lists);
    } catch (error) {
      console.error('Error fetching data:', error);
      setPresentation([]);
      setExperiences([]);
      setEducation([]);
      setProjects([]);
      setSocial([]);
    } finally {
      setLoaded(true);
    }
  };


  const handleScroll = () => {
    const sections = document.querySelectorAll('.section-container');
    sections.forEach((section, index) => {
      if (section) {
        const rect = section.getBoundingClientRect();
        const cards = section.querySelectorAll('.card');
        if (rect.top <= window.innerHeight && rect.bottom >= 0) {
          setBackgroundColor(interpolateColors(colorsRef.current[section.id], colorsRef.current[sections[index + 1] ? sections[index + 1].id : section.id], Math.max(0, window.innerHeight - rect.top) / (rect.bottom - rect.top)));
          cards.forEach(card => {
            card.classList.remove('fade-out');
            card.classList.add('fade-in');
          });
        } else {
          cards.forEach(card => {
            card.classList.remove('fade-in');
            card.classList.add('fade-out');
          });
        }
      }
    });
  };

  const interpolateColors = (color1, color2, factor) => {
    const result = color1.slice(1).match(/.{2}/g)
      .map((hex, i) => parseInt(hex, 16))
      .map((val, i) => Math.round(val + factor * (parseInt(color2.slice(1).match(/.{2}/g)[i], 16) - val)));
    return `#${result.map(v => v.toString(16).padStart(2, '0')).join('')}`;
  };

  const handleTone = (tone) => {
    // La photo s'ouvre sur sa propre teinte, puis le fondu reprend vers les couleurs des sections.
    colorsRef.current = withTone(sectionColors, tone);
    handleScroll();
  };

  // Arrivée depuis une autre page (/#projets-12) : la position n'est connue qu'une fois le contenu affiché.
  useEffect(() => {
    if (!loaded || !window.location.hash) return;
    const frame = requestAnimationFrame(() => goTo(decodeURIComponent(window.location.hash.slice(1)), 'instant'));
    return () => cancelAnimationFrame(frame);
  }, [loaded]);

  // Sur le fond animé, la barre et le panneau n'apparaissent qu'au fil des premiers défilements.
  useEffect(() => {
    const container = containerRef.current;
    if (!loaded) return;
    if (!hasBackground) {
      container.style.setProperty('--nav', 1);
      return;
    }
    const revealNav = () => {
      const progress = (window.scrollY - window.innerHeight * 0.05) / (window.innerHeight * 0.35);
      container.style.setProperty('--nav', Math.min(1, Math.max(0, progress)));
    };
    revealNav();
    window.addEventListener('scroll', revealNav, { passive: true });
    return () => window.removeEventListener('scroll', revealNav);
  }, [loaded, hasBackground]);

  return (
    <div className={`homepage-container with-nav-reveal ${panelClass}`} style={{ '--page-color': backgroundColor }} ref={containerRef}>
      <Navbar togglePanel={handleTogglePanel} isVisible={panelVisible} />
      <LateralPanel isVisible={panelVisible} />
      <div className={`content-container ${panelVisible ? '' : 'shift-left'}`}>
        <Section
          title=''
          id="presentation"
          data={presentation}
          component={PresentationCard}
          className={hasBackground ? 'with-background' : ''}
          onTone={handleTone}
        />
        <Section title={t.titles.experience} id="experience" data={experiences} component={ExperienceCard} />
        <Section title={t.titles.formation} id="formation" data={education} component={EducationCard} />
        <Section title={t.titles.projets} id="projets" data={projects} component={ProjectCard} />
        <Section title={t.titles.social} id="social" data={social} component={SocialCard} />
      </div>
      <Footer togglePanel={handleTogglePanel} isVisible={panelVisible} />
      <ProjectOverlay projects={projects} isVisible={panelVisible} />
    </div>
  );
}

export const Section = ({ title, id, data = [], component: CardComponent, className = '', ...cardProps }) => {
  const { localize } = useLanguage();
  const localized = useMemo(() => data.map(localize), [data, localize]);

  return (
    <div className={`section-container ${className}`} id={id}>
      <h1>{title}</h1>
      {id === 'projets' ? (
        <ProjectFilters data={localized} component={CardComponent} cardProps={cardProps} />
      ) : (
        <div className="card-container">
          {data.map(item => (
            <CardComponent key={item.id} data={localize(item)} {...cardProps} />
          ))}
        </div>
      )}
    </div>
  );
};

export default Homepage;
