'use client';

import React, { useEffect, useRef, useState } from 'react';
import { FaDownload } from 'react-icons/fa';
import PresentationBackground from './PresentationBackground';
import { toImageUrl } from '../../../lib/image-url';
import { useLanguage } from '../../../lib/language';

// « CV-Raphael-Mottelet.pdf » : nom du fichier enregistré par le visiteur.
const getCvName = (data) => `${['CV', data.firstname, data.name].filter(Boolean).join('-')}.pdf`
  .normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^\w.-]+/g, '-');

const PresentationCard = ({ data, onTone }) => {
  const { t } = useLanguage();
  const descriptionRef = useRef(null);
  const [isVisible, setIsVisible] = useState(false);

  const handleScroll = () => {
    if (descriptionRef.current.getBoundingClientRect().top < window.innerHeight) {
      setIsVisible(true);
      window.removeEventListener('scroll', handleScroll);
    }
  };

  useEffect(() => {
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const imageUrl = toImageUrl(data.image);

  const lines = data.description.split('\n');
  const title = <p className="presentation-card-title">{data.title}</p>;

  const identity = (
    <div className='personnal-presentation-container'>
      <img src={imageUrl} className="presentation-card-image" alt="Presentation" />
      <div className="personnal-presentation-paragraph">
        <p className="personnal-presentation-text">{data.firstname}</p>
        <p className="personnal-presentation-text">{data.name}</p>
        <p className="personnal-presentation-text">{data.age}</p>
        <p className="personnal-presentation-text-job">{data.job}</p>
      </div>
    </div>
  );

  const description = (
    <div
      className={`presentation-card-description ${isVisible ? 'fade-in' : ''}`}
      ref={descriptionRef}
    >
      {lines.map((line, index) => (
        <p key={index} className="typing-animation">{line}</p>
      ))}
      {/* Le CV s'envoie dans l'administration (Présentation) ; sans CV, pas de bouton. */}
      {data.cv && (
        <div className="presentation-cv">
          <a className="presentation-cv-button" href={toImageUrl(data.cv)} download={getCvName(data)}>
            <FaDownload aria-hidden="true" />
            {t.downloadCv}
          </a>
        </div>
      )}
    </div>
  );

  // Avec des photos, elles deviennent le fond de l'écran et le contenu défile par-dessus.
  if (data.photos?.length) {
    // Si la première photo a un plan moyen découpé, le titre s'affiche derrière lui.
    const titleBehind = Boolean(data.photos[0].cutout_middle);
    return (
      <PresentationBackground photos={data.photos} title={titleBehind ? title : null} onTone={onTone}>
        <div className="presentation-step opening">
          <div className="presentation-stage">
            <div className={`presentation-step-content presentation-hero ${titleBehind ? 'hint-only' : ''}`}>
              {!titleBehind && title}
              <span className="presentation-hint" aria-hidden="true"></span>
            </div>
          </div>
        </div>
        <div className="presentation-step">
          <div className="presentation-stage">
            <div className="presentation-step-content presentation-card with-photos">{identity}</div>
          </div>
        </div>
        <div className="presentation-text">{description}</div>
      </PresentationBackground>
    );
  }

  return (
    <div className='presentation-card'>
      {title}
      {identity}
      {description}
    </div>
  );
};

export default PresentationCard;
