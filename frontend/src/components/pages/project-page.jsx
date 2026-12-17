'use client';

import React, { useEffect, useRef, useState } from 'react';
import Navbar from './navbar';
import LateralPanel from './lateral_panel';
import Footer from './footer';
import ProjectContent from './project-content';
import { fetchList } from '../../lib/api';
import { useLanguage } from '../../lib/language';
import { usePanel } from '../../lib/use-panel';

// Page d'un projet ouverte directement par son adresse (lien partagé, rechargement).
function ProjectPage({ id }) {
  const { t } = useLanguage();
  const [project, setProject] = useState(null);
  const [state, setState] = useState('loading');
  const { panelVisible, handleTogglePanel, panelClass } = usePanel();
  const contentRef = useRef(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await fetchList('projects');
        if (!response.ok) {
          throw new Error('Error fetching data');
        }
        const found = (await response.json() || []).find(item => String(item.id) === id);
        setProject(found ?? null);
        setState(found ? 'ready' : 'missing');
      } catch (error) {
        console.error('Error fetching data:', error);
        setState('missing');
      }
    };
    fetchData();
  }, [id]);

  // Pas de fiche d'où venir : on rejoint l'accueil, directement sur celle du projet.
  const handleClose = async () => {
    await contentRef.current.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(20px)' }], { duration: 300, easing: 'ease-in-out', fill: 'forwards' }).finished;
    window.location.href = project ? `/#projets-${id}` : '/#projets';
  };

  return (
    <div className={`homepage-container ${panelClass}`} style={{ backgroundColor: 'var(--project-color)' }}>
      <Navbar togglePanel={handleTogglePanel} isVisible={panelVisible} />
      <LateralPanel isVisible={panelVisible} />
      <div className={`project-page-direct ${panelVisible ? 'panel-visible' : ''} ${state}`} ref={contentRef}>
        {project && <ProjectContent data={project} onClose={handleClose} />}
        {state === 'missing' && (
          <div className="project-page-content">
            <p className="project-page-missing">{t.project.missing}</p>
            <button type="button" className="project-page-close" onClick={handleClose}>{t.project.close}</button>
          </div>
        )}
      </div>
      <Footer isVisible={panelVisible} />
    </div>
  );
}

export default ProjectPage;
