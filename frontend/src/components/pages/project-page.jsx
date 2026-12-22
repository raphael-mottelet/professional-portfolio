'use client';

import React, { useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import Navbar from './navbar';
import LateralPanel from './lateral_panel';
import Footer from './footer';
import ProjectContent from './project-content';
import { fetchList } from '../../api/site-api';
import { useLanguage } from '../../site/language';
import { usePanel } from './use-lateral-panel';

// Page d'un projet ouverte directement par son adresse (lien partagé, rechargement).
function ProjectPage({ id }) {
  const { t } = useLanguage();
  const [project, setProject] = useState(null);
  const [state, setState] = useState('loading');
  const [leaving, setLeaving] = useState(false);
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
    // Animation de départ : .project-page-direct.is-leaving, dans pages-style/project-open-animation.css.
    flushSync(() => setLeaving(true));
    await Promise.all(contentRef.current.getAnimations().map(animation => animation.finished.catch(() => {})));
    window.location.href = project ? `/#projets-${id}` : '/#projets';
  };

  return (
    <div className={`homepage-container project-direct-page ${panelClass}`}>
      <Navbar togglePanel={handleTogglePanel} isVisible={panelVisible} />
      <LateralPanel isVisible={panelVisible} />
      <div className={`project-page-direct ${panelVisible ? 'panel-visible' : ''} ${state} ${leaving ? 'is-leaving' : ''}`} ref={contentRef}>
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
