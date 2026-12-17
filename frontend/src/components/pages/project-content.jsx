import React from 'react';
import { FaGithub, FaTimes } from 'react-icons/fa';
import { useLanguage } from '../../lib/language';
import { getImages, getTechs } from '../../lib/projects';
import ProjectGallery from './project-gallery';
import TechTags from './Cards/TechTags';

// Tout ce qu'on sait d'un projet. data-fly : vole depuis la fiche ; data-rise : apparaît ensuite.
const ProjectContent = ({ data, onClose }) => {
  const { t, localize } = useLanguage();
  const project = localize(data);
  const images = getImages(data);
  const paragraphs = (project.details ?? '').split(/\n\s*\n/).map(text => text.trim()).filter(Boolean);

  return (
    <article className="project-page-content">
      <button type="button" className="project-page-close" onClick={onClose} data-rise="">
        <FaTimes aria-hidden="true" /> {t.project.close}
      </button>
      <h1 className="project-page-title"><span data-fly="title">{project.name}</span></h1>
      <div data-rise=""><TechTags names={getTechs(project)} className="project-page-techs" /></div>
      <div className={`project-page-columns ${images.length ? '' : 'without-images'}`}>
        {images.length > 0 && (
          <div className="project-page-bubble"><ProjectGallery images={images} name={project.name} /></div>
        )}
        <div className="project-page-bubble project-page-text" data-rise="">
          {project.description && <p className="project-page-description">{project.description}</p>}
          {paragraphs.map((text, i) => <p key={i}>{text}</p>)}
          {project.github && (
            <a href={project.github} target="_blank" rel="noopener noreferrer" className="project-page-github">
              <FaGithub size={28} aria-hidden="true" /> {t.project.github}
            </a>
          )}
        </div>
      </div>
    </article>
  );
};

export default ProjectContent;
