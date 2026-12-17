'use client';

import React, { useEffect, useRef, useState } from 'react';
import { toImageUrl } from '../../../lib/image-url';

const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));
const ease = (value) => (value < 0.5 ? 4 * value ** 3 : 1 - (-2 * value + 2) ** 3 / 2);

// Découpe de sortie : nombre de bandes, et part du mouvement qui décale leur départ.
const STRIPS = 7;
const STAGGER = 0.45;

// Profondeur des plans : plus un plan est proche, plus il grandit quand on avance.
// origin est le point vers lequel on avance, en fraction de l'écran.
const PLANES = {
  flat: { zoom: 0.45, origin: [0.5, 0.5] },
  back: { zoom: 0.1, origin: [0.5, 0.35] },
  middle: { zoom: 0.55, origin: [0.5, 1] },
  front: { zoom: 1.1, origin: [0.6, 1] },
};
// Avec plusieurs photos, chaque scène est plus courte : le mouvement est moins ample.
const AMPLITUDE = { 1: 1, 2: 0.7, 3: 0.55 };

// Couleur de page accordée à une photo : sa teinte moyenne, en version claire et douce.
const getTone = (image) => {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const context = canvas.getContext('2d');
  context.drawImage(image, 0, 0, 1, 1);
  const [r, g, b] = [...context.getImageData(0, 0, 1, 1).data].map(v => v / 255);

  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const delta = max - min;
  let hue = 0;
  if (delta) {
    if (max === r) hue = ((g - b) / delta + 6) % 6;
    else if (max === g) hue = (b - r) / delta + 2;
    else hue = (r - g) / delta + 4;
  }
  const saturation = delta ? delta / (1 - Math.abs(max + min - 1)) : 0;
  // Une photo presque grise donne une page presque grise ; les autres gardent une couleur franche.
  const s = saturation < 0.08 ? saturation : clamp(saturation, 0.4, 0.6);
  const l = 0.7;

  const channel = (n) => {
    const k = (n + hue * 2) % 12;
    const value = l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1));
    return Math.round(value * 255).toString(16).padStart(2, '0');
  };
  return `#${channel(0)}${channel(8)}${channel(4)}`;
};

// La photo s'ouvre en bandes qui se retirent tour à tour vers le haut et vers le bas.
const getStripsClip = (exit) => {
  const top = [];
  const bottom = [];
  for (let i = 0; i < STRIPS; i++) {
    const local = 100 * ease(clamp((exit - (i / (STRIPS - 1)) * STAGGER) / (1 - STAGGER)));
    const [from, to] = i % 2 ? [local, 100] : [0, 100 - local];
    const left = (100 * i) / STRIPS;
    const right = (100 * (i + 1)) / STRIPS;
    top.push(`${left}% ${from}%`, `${right}% ${from}%`);
    bottom.unshift(`${right}% ${to}%`, `${left}% ${to}%`);
  }
  return `polygon(${[...top, ...bottom].join(', ')})`;
};

// Un plan : la photo entière, ou seulement la partie opaque de sa découpe.
// Il est dessiné à sa taille finale puis réduit, pour rester net quand on avance.
const Plane = ({ photo, kind, cutout, amplitude, onLoad, imageRef }) => {
  const { zoom, origin: [x, y] } = PLANES[kind];
  const max = 1 + zoom * amplitude;
  const mask = cutout && `url("${toImageUrl(cutout)}")`;
  return (
    <img
      className="presentation-plane"
      data-max={max}
      src={toImageUrl(photo.image)}
      alt=""
      crossOrigin="anonymous"
      ref={imageRef}
      onLoad={onLoad}
      style={{
        width: `${100 * max}%`,
        height: `${100 * max}%`,
        left: `${-100 * (max - 1) * x}%`,
        top: `${-100 * (max - 1) * y}%`,
        transformOrigin: `${100 * x}% ${100 * y}%`,
        transform: `scale(${1 / max})`,
        objectPosition: photo.framing,
        ...(mask && {
          maskImage: mask,
          WebkitMaskImage: mask,
          maskPosition: photo.framing,
          WebkitMaskPosition: photo.framing,
        }),
      }}
    />
  );
};

// Fond d'écran animé par le défilement, à partir d'une, deux ou trois photos.
// On avance dans chaque photo, plan par plan si elle est découpée, puis elle s'ouvre
// sur la suivante ; la dernière s'ouvre sur la couleur de la page.
// title n'est fourni que s'il doit passer derrière le plan moyen de la première photo.
const PresentationBackground = ({ photos, title, onTone, children }) => {
  const trackRef = useRef(null);
  const layerRef = useRef(null);
  const [ready, setReady] = useState(false);
  const count = photos.length;
  const amplitude = AMPLITUDE[count] ?? AMPLITUDE[3];

  useEffect(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const track = trackRef.current;
    const layer = layerRef.current;
    const scenes = [...layer.querySelectorAll('.presentation-photo')].map(element => ({
      element,
      planes: [...element.querySelectorAll('.presentation-plane')].map(image => ({ image, max: Number(image.dataset.max) })),
    }));
    const backTitle = layer.querySelector('.presentation-back-title');
    const steps = [...track.querySelectorAll('.presentation-step')];
    let frame = null;
    let current = null;

    const render = (scrolled, height) => {
      // La dernière photo s'ouvre pendant que la section suivante arrive.
      const end = Math.max(1, track.offsetHeight - height * 1.3);
      const length = end / count;

      scenes.forEach(({ element, planes }, index) => {
        const last = index === count - 1;
        const duration = last ? height * 0.95 : Math.min(height * 0.9, length * 0.6);
        const exitStart = last ? end : (index + 1) * length - duration;
        const exit = clamp((scrolled - exitStart) / duration);
        const start = index === 0 ? 0 : index * length - duration;
        const visible = exit < 1 && (index === 0 || scrolled >= start - duration * 0.5);
        element.style.visibility = visible ? 'visible' : 'hidden';
        if (!visible) return;

        if (reduced) {
          element.style.opacity = 1 - exit;
          return;
        }
        const life = clamp((scrolled - start) / (exitStart + duration - start));
        planes.forEach(({ image, max }) => {
          image.style.transform = `scale(${(1 + (max - 1) * life) / max})`;
        });
        element.style.clipPath = exit > 0 ? getStripsClip(exit) : '';
      });

      // Le titre descend et disparaît derrière le plan moyen.
      if (backTitle) {
        const sink = clamp(scrolled / (height * 1.1));
        backTitle.style.transform = reduced ? '' : `translateY(${30 * sink ** 1.4}vh) scale(${1 - 0.12 * sink})`;
        backTitle.style.opacity = 1 - clamp((sink - 0.75) / 0.25);
      }

      // Les étapes restent à l'écran, et se relaient.
      steps.forEach((step, index) => {
        const rect = step.getBoundingClientRect();
        const hold = Math.max(1, rect.height - height);
        const inside = clamp(-rect.top / hold);
        const enter = index === 0 ? 1 : clamp(1 - rect.top / (height * 0.55));
        const leave = clamp((inside - 0.6) / 0.4);
        const content = step.firstElementChild.firstElementChild;
        content.style.opacity = enter * (1 - leave);
        content.style.visibility = enter * (1 - leave) > 0.01 ? 'visible' : 'hidden';
        if (!reduced) {
          content.style.transform = `translateY(${8 * (1 - enter) - 10 * leave}vh) scale(${1 - 0.06 * (1 - enter) + 0.06 * leave})`;
        }
      });
    };

    const update = () => {
      frame = null;
      const height = window.innerHeight;
      const target = -track.getBoundingClientRect().top;
      // Léger retard sur la molette : le mouvement reste fluide même par à-coups.
      if (current === null || reduced || Math.abs(target - current) > height * 3) current = target;
      current += (target - current) * 0.14;
      if (Math.abs(target - current) < 0.5) current = target;
      render(current, height);
      if (current !== target) frame = requestAnimationFrame(update);
    };

    const handleScroll = () => {
      if (frame === null) frame = requestAnimationFrame(update);
    };

    handleScroll();
    window.addEventListener('scroll', handleScroll, { passive: true });
    window.addEventListener('resize', handleScroll);
    return () => {
      window.removeEventListener('scroll', handleScroll);
      window.removeEventListener('resize', handleScroll);
      cancelAnimationFrame(frame);
    };
  }, [count]);

  const handleLoad = (event, index) => {
    if (index === 0) setReady(true);
    if (index === count - 1 && onTone) {
      try {
        onTone(getTone(event.target));
      } catch (error) {
        console.error('Error reading photo color:', error);
      }
    }
  };

  // Une photo déjà en cache peut être chargée avant que React n'écoute l'événement.
  const checkLoaded = (image, index) => {
    if (image && image.complete && image.naturalWidth && index === 0) setReady(true);
  };

  return (
    // Avec trois photos, la page s'allonge pour laisser à chacune le temps d'exister.
    <div className="presentation-track" ref={trackRef} style={{ '--length': Math.max(1, count / 2.5) }}>
      <div className={`presentation-background ${ready ? 'ready' : ''}`} ref={layerRef}>
        {photos.map((photo, index) => {
          const layered = photo.cutout_middle || photo.cutout_front;
          const shared = { photo, amplitude };
          return (
            <div key={photo.id} className="presentation-photo" style={{ zIndex: count - index }}>
              <Plane
                {...shared}
                kind={layered ? 'back' : 'flat'}
                imageRef={(image) => checkLoaded(image, index)}
                onLoad={(event) => handleLoad(event, index)}
              />
              {index === 0 && title && (
                <div className="presentation-back-title">
                  <div className="presentation-hero">{title}</div>
                </div>
              )}
              {photo.cutout_middle && <Plane {...shared} kind="middle" cutout={photo.cutout_middle} />}
              {photo.cutout_front && <Plane {...shared} kind="front" cutout={photo.cutout_front} />}
            </div>
          );
        })}
      </div>
      {children}
    </div>
  );
};

export default PresentationBackground;
