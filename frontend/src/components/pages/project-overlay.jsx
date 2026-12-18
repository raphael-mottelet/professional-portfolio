'use client';

import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { usePathname } from 'next/navigation';
import { getProjectId } from '../../lib/projects';
import { getCard, playEnter, playExit } from '../../lib/project-animation';
import ProjectContent from './project-content';

// Page d'un projet ouverte depuis sa fiche : la fiche s'agrandit jusqu'à remplir l'écran, puis s'y referme.
// La page d'origine reste en dessous, au même endroit. Le bouton « précédent » du navigateur ferme aussi.
const ProjectOverlay = ({ projects, isVisible }) => {
  const id = getProjectId(usePathname());
  // Projet affiché : il le reste jusqu'à la fin de l'animation de fermeture.
  const [shownId, setShownId] = useState(null);
  const overlayRef = useRef(null);
  const project = projects.find(item => String(item.id) === shownId);

  useEffect(() => {
    if (id) {
      setShownId(id);
      return;
    }
    if (!overlayRef.current) return;
    let cancelled = false;
    const shown = overlayRef.current.dataset.id;
    playExit(overlayRef.current, getCard(shown)).then(() => {
      if (cancelled) return;
      setShownId(null);
    });
    return () => {
      cancelled = true;
    };
  }, [id]);

  // La page d'origine ne défile plus et ne reçoit plus le clavier tant que le projet est ouvert.
  useLayoutEffect(() => {
    if (!project) return;
    const root = document.documentElement;
    const behind = overlayRef.current.parentElement.querySelectorAll(':scope > .content-container, :scope > footer');
    const scrollbar = window.innerWidth - root.clientWidth;
    // Styles dans pages-style/project-open-animation.css.
    root.style.setProperty('--scrollbar-width', `${scrollbar}px`);
    root.classList.add('project-overlay-open');
    behind.forEach(element => { element.inert = true; });
    return () => {
      root.classList.remove('project-overlay-open');
      root.style.removeProperty('--scrollbar-width');
      behind.forEach(element => { element.inert = false; });
    };
  }, [project]);

  useLayoutEffect(() => {
    if (!project) return;
    const overlay = overlayRef.current;
    const card = getCard(shownId);
    playEnter(overlay, card);
    overlay.querySelector('.project-page-close').focus({ preventScroll: true });
    return () => {
      if (!card) return;
      card.classList.remove('is-open-in-page');
      card.querySelector('.project-card-open').focus({ preventScroll: true });
    };
    // Une seule fois par ouverture, pas à chaque rafraîchissement des données.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [shownId, Boolean(project)]);

  const handleClose = useCallback(() => window.history.back(), []);

  useEffect(() => {
    if (!id) return;
    const handleKeyDown = (e) => {
      // Échap ferme d'abord l'image en plein écran, s'il y en a une.
      if (e.key === 'Escape' && !e.defaultPrevented && !document.querySelector('dialog[open]')) handleClose();
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [id, handleClose]);

  if (!project) return null;
  return (
    <div className="project-overlay" ref={overlayRef} data-id={shownId}>
      <div className="project-overlay-bubble"></div>
      <div className={`project-overlay-scroll ${isVisible ? 'panel-visible' : ''}`}>
        <ProjectContent data={project} onClose={handleClose} />
      </div>
    </div>
  );
};

export default ProjectOverlay;
