'use client';

import React, { useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import { useLanguage } from '../../../site/language';

// Cases cochées dans l'administration pour chaque projet.
const FILTERS = ['deployed', 'git_repo', 'personal', 'company'];
// Un projet est soit personnel, soit en entreprise : cocher les deux montre les deux.
const KINDS = ['personal', 'company'];

// Les animations des fiches sont dans cards-css/project-filters.css ; ici, on pose leurs classes
// et on mesure le déplacement de chaque fiche (--filter-move-x, --filter-move-y).
const play = async (cards, className, keep = false) => {
  cards.forEach(card => {
    card.classList.remove(className);
    void card.offsetWidth; // relance l'animation si la classe était déjà là
    card.classList.add(className);
  });
  const animations = cards.flatMap(card => card.getAnimations().filter(animation => animation instanceof CSSAnimation));
  await Promise.all(animations.map(animation => animation.finished.catch(() => {})));
  if (!keep) cards.forEach(card => card.classList.remove(className));
};

export const matches = (project, active) => {
  const kinds = active.filter(key => KINDS.includes(key));
  return active.every(key => KINDS.includes(key) || project[key])
    && (kinds.length === 0 || kinds.some(key => project[key]));
};

const visibleIds = (data, active) => new Set(data.filter(item => matches(item, active)).map(item => item.id));

// Filtre de la section projets : les fiches retirées s'effacent, les autres glissent à leur nouvelle place.
const ProjectFilters = ({ data, component: CardComponent, cardProps }) => {
  const { t } = useLanguage();
  const [active, setActive] = useState([]);
  const [shown, setShown] = useState(() => visibleIds(data, []));
  const shownRef = useRef(shown);
  const activeRef = useRef(active);
  const containerRef = useRef(null);
  const queue = useRef(Promise.resolve());

  // Nouveau contenu ou changement de langue : pas d'animation.
  useEffect(() => {
    const next = visibleIds(data, activeRef.current);
    shownRef.current = next;
    setShown(next);
  }, [data]);

  const cardOf = id => containerRef.current?.querySelector(`[data-project="${id}"]`);

  const run = async (nextActive) => {
    const target = visibleIds(data, nextActive);
    const before = shownRef.current;

    // 1. Les fiches retirées s'effacent sur place (elles restent effacées jusqu'à leur retrait).
    const leaving = [...before].filter(id => !target.has(id)).map(cardOf).filter(Boolean);
    await play(leaving, 'is-filtered-out', true);

    // 2. Les fiches restantes partent de leur ancienne place vers la nouvelle.
    const first = new Map();
    target.forEach(id => {
      const card = before.has(id) && cardOf(id);
      if (card) first.set(id, card.getBoundingClientRect());
    });
    shownRef.current = target;
    flushSync(() => setShown(target));

    // 3. Les fiches qui reviennent apparaissent à leur place.
    const entering = [];
    const moving = [];
    target.forEach(id => {
      const card = cardOf(id);
      if (!card) return;
      const from = first.get(id);
      if (!from) {
        entering.push(card);
        return;
      }
      const to = card.getBoundingClientRect();
      if (from.left === to.left && from.top === to.top) return;
      card.style.setProperty('--filter-move-x', `${from.left - to.left}px`);
      card.style.setProperty('--filter-move-y', `${from.top - to.top}px`);
      moving.push(card);
    });
    await Promise.all([play(entering, 'is-filtered-in'), play(moving, 'is-filter-moving')]);
  };

  const toggle = (key) => {
    const next = activeRef.current.includes(key)
      ? activeRef.current.filter(item => item !== key)
      : FILTERS.filter(item => item === key || activeRef.current.includes(item));
    activeRef.current = next;
    setActive(next);
    // Un clic pendant une animation attend la fin de la précédente.
    queue.current = queue.current.then(() => run(next));
  };

  const list = data.filter(item => shown.has(item.id));

  return (
    <>
      <div className="project-filters" role="group" aria-label={t.filters.label}>
        {FILTERS.map(key => (
          <label key={key} className="project-filter">
            <input type="checkbox" checked={active.includes(key)} onChange={() => toggle(key)} />
            <span>{t.filters[key]}</span>
          </label>
        ))}
      </div>
      <div className="card-container" ref={containerRef}>
        {list.map(item => (
          <CardComponent key={item.id} data={item} {...cardProps} />
        ))}
      </div>
      {data.length > 0 && list.length === 0 && <p className="project-filters-empty">{t.filters.empty}</p>}
    </>
  );
};

export default ProjectFilters;
