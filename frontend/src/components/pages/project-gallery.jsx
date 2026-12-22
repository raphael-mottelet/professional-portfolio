import React, { useRef, useState } from 'react';
import { FaChevronLeft, FaChevronRight, FaTimes } from 'react-icons/fa';
import { useLanguage } from '../../site/language';

// Galerie d'un projet : une grande image, ses vignettes, et l'affichage en plein écran.
const ProjectGallery = ({ images, name }) => {
  const { t, localize } = useLanguage();
  const [index, setIndex] = useState(0);
  const dialogRef = useRef(null);
  const several = images.length > 1;
  const current = localize(images[index]);
  const label = [t.project.kinds[current.kind], current.caption].filter(Boolean).join(' : ');
  const alt = label || name;

  const move = (step) => setIndex((index + step + images.length) % images.length);

  const handleKeyDown = (e) => {
    if (!several) return;
    if (e.key === 'ArrowLeft') move(-1);
    if (e.key === 'ArrowRight') move(1);
  };

  const arrows = several && (
    <>
      <button type="button" className="gallery-arrow previous" onClick={() => move(-1)} aria-label={t.project.previous}><FaChevronLeft /></button>
      <button type="button" className="gallery-arrow next" onClick={() => move(1)} aria-label={t.project.next}><FaChevronRight /></button>
    </>
  );

  return (
    <div className="gallery" onKeyDown={handleKeyDown}>
      <div className="gallery-stage">
        <button type="button" className="gallery-main" onClick={() => dialogRef.current.showModal()} aria-label={`${t.project.enlarge} : ${alt}`}>
          <img key={current.id} src={current.url} alt={alt} width={current.width} height={current.height} data-fly={index === 0 ? 'image' : undefined} />
        </button>
        {arrows}
      </div>
      {label && <p className="gallery-caption">{label}</p>}
      {several && (
        <div className="gallery-thumbs">
          {images.map(localize).map((image, i) => (
            <button
              type="button"
              key={image.id}
              className={`gallery-thumb ${i === index ? 'active' : ''}`}
              onClick={() => setIndex(i)}
              aria-label={image.caption || t.project.kinds[image.kind] || name}
              aria-current={i === index}
            >
              <img src={image.url} alt="" loading="lazy" />
            </button>
          ))}
        </div>
      )}
      <dialog className="lightbox" ref={dialogRef} aria-label={alt} onClick={(e) => { if (e.target === e.currentTarget) dialogRef.current.close(); }}>
        <img src={current.url} alt={alt} />
        {label && <p>{label}</p>}
        <a href={current.url} target="_blank" rel="noopener noreferrer">{t.project.fullSize}</a>
        {arrows}
        <button type="button" className="lightbox-close" onClick={() => dialogRef.current.close()} aria-label={t.project.closeImage}><FaTimes /></button>
      </dialog>
    </div>
  );
};

export default ProjectGallery;
