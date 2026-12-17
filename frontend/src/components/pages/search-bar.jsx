'use client';

import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faSchool, faBriefcase, faProjectDiagram, faUsers, faBook, faRobot } from '@fortawesome/free-solid-svg-icons';
import { useLanguage } from '../../lib/language';
import { buildIndex, complete, getExcerpt, goTo, highlight, loadSearchContent, search } from '../../lib/search';

// Mêmes icônes que le panneau latéral.
const icons = {
  presentation: faBook,
  experience: faBriefcase,
  formation: faSchool,
  projets: faProjectDiagram,
  social: faUsers,
  agent: faRobot,
};

const Highlighted = ({ text, query }) => highlight(text, query).map((part, i) => (
  part.match ? <mark key={i}>{part.text}</mark> : <React.Fragment key={i}>{part.text}</React.Fragment>
));

const SearchBar = () => {
  const language = useLanguage();
  const { t } = language;
  const pathname = usePathname();
  const router = useRouter();
  const listId = useId();
  const containerRef = useRef(null);
  const inputRef = useRef(null);
  const [query, setQuery] = useState('');
  const [lists, setLists] = useState(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);

  const index = useMemo(() => buildIndex(lists, language), [lists, language]);
  const searching = query.trim() !== '';
  // Champ vide : on propose les sections du site.
  const results = useMemo(() => (searching ? search(index, query) : index.slice(0, 6)), [index, query, searching]);
  const completion = open && searching ? complete(results, query) : '';

  useEffect(() => {
    const handlePointerDown = (e) => {
      if (!containerRef.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener('pointerdown', handlePointerDown);
    return () => document.removeEventListener('pointerdown', handlePointerDown);
  }, []);

  const handleFocus = async () => {
    setOpen(true);
    try {
      setLists(await loadSearchContent());
    } catch (error) {
      // Les sections restent proposées même si le contenu n'est pas disponible.
      console.error('Error fetching data:', error);
    }
  };

  const handleChange = (e) => {
    setQuery(e.target.value);
    setActive(0);
    setOpen(true);
  };

  const handleSelect = (entry) => {
    setOpen(false);
    setQuery('');
    inputRef.current.blur();
    if (entry.page) router.push(entry.page);
    else if (pathname === '/') goTo(entry.key);
    else window.location.href = `/#${entry.key}`;
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Escape') {
      setOpen(false);
      return;
    }
    const atEnd = inputRef.current.selectionStart === query.length;
    if (completion && ((e.key === 'Tab' && !e.shiftKey) || (e.key === 'ArrowRight' && atEnd))) {
      e.preventDefault();
      setQuery(query + completion);
      setActive(0);
      return;
    }
    if (e.key === 'Tab') setOpen(false);
    if (!results.length) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      setOpen(true);
      const step = e.key === 'ArrowDown' ? 1 : -1;
      setActive((active + step + results.length) % results.length);
    }
    if (e.key === 'Enter' && open) {
      e.preventDefault();
      handleSelect(results[active]);
    }
  };

  return (
    <div className="search navbar-item" ref={containerRef}>
      <div className="search-field">
        <span className="search-completion" aria-hidden="true">
          <span>{query}</span>{completion}
        </span>
        <input
          ref={inputRef}
          type="text"
          role="combobox"
          placeholder={t.search}
          aria-label={t.search}
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="both"
          aria-activedescendant={open && results.length ? `${listId}-${active}` : undefined}
          autoComplete="off"
          spellCheck="false"
          enterKeyHint="search"
          value={query}
          onFocus={handleFocus}
          onClick={() => setOpen(true)}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
        />
      </div>
      {open && (
        <ul className="search-results" id={listId} role="listbox">
          {results.map((entry, i) => {
            const excerpt = searching ? getExcerpt(entry, query) : '';
            return (
              <li
                key={entry.key}
                id={`${listId}-${i}`}
                role="option"
                aria-selected={i === active}
                className={`search-result ${i === active ? 'active' : ''}`}
                ref={i === active ? (element) => element?.scrollIntoView({ block: 'nearest' }) : undefined}
                onMouseMove={() => setActive(i)}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => handleSelect(entry)}
              >
                <FontAwesomeIcon icon={icons[entry.section]} className="search-result-icon" />
                <span className="search-result-text">
                  <span className="search-result-title"><Highlighted text={entry.title} query={query} /></span>
                  {excerpt && <span className="search-result-excerpt"><Highlighted text={excerpt} query={query} /></span>}
                </span>
                <span className="search-result-category">{entry.category}</span>
              </li>
            );
          })}
          {!results.length && <li className="search-empty" role="option" aria-selected="false" aria-disabled="true">{t.searchEmpty} « {query.trim()} »</li>}
        </ul>
      )}
    </div>
  );
};

export default SearchBar;
