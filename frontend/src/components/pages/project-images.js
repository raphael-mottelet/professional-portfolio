import { toImageUrl } from './Cards/image-url';

export const getTechs = (project) => (project.technologies?.length
  ? project.technologies
  : (project.techs ?? '').split(',').map(name => name.trim()).filter(Boolean));

// Toutes les images d'un projet : celle de la fiche, puis la galerie. La première sert de vignette.
export const getImages = (project) => [
  ...(project.imageSrc ? [{ id: 'cover', image: project.imageSrc }] : []),
  ...(project.gallery ?? []),
].map(image => ({ ...image, url: toImageUrl(image.image) }));

export const getProjectPath = (id) => `/projects/${id}`;
export const getProjectId = (pathname) => pathname?.match(/^\/projects\/(\d+)\/?$/)?.[1] ?? null;
