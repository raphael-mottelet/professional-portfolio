import React, { useLayoutEffect, useRef, useState } from 'react';

// Étiquettes des technologies. Avec « rows », ce qui dépasse de ce nombre de lignes est résumé par « +3 ».
const TechTags = ({ names, rows, className = '' }) => {
  const listRef = useRef(null);
  const [visible, setVisible] = useState(names.length);
  const [width, setWidth] = useState(0);
  const key = names.join('|');

  useLayoutEffect(() => {
    if (!rows) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.round(entry.contentRect.width)));
    observer.observe(listRef.current);
    return () => observer.disconnect();
  }, [rows]);

  // Nouvelle largeur ou nouvelles étiquettes : on repart de tout, puis on retire jusqu'à ce que ça tienne.
  useLayoutEffect(() => {
    setVisible(names.length);
  }, [key, width, names.length]);

  useLayoutEffect(() => {
    if (!rows || visible === 0) return;
    const lines = new Set([...listRef.current.children].map(tag => tag.offsetTop));
    if (lines.size > rows) setVisible(visible - 1);
  }, [key, rows, visible, width]);

  if (!names.length) return null;
  return (
    <ul className={`tech-tags ${className}`} ref={listRef}>
      {names.slice(0, visible).map(name => <li key={name} className="tech-tag">{name}</li>)}
      {visible < names.length && <li className="tech-tag more" title={names.slice(visible).join(', ')}>+{names.length - visible}</li>}
    </ul>
  );
};

export default TechTags;
