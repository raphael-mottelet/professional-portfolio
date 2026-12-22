import React from 'react';
import { useLanguage } from '../../../lib/language';
import { FaGithub, FaHandPointer } from 'react-icons/fa';
import { getImages, getProjectPath, getTechs } from '../../../lib/projects';
import TechTags from './TechTags';

const ProjectCard = ({ data }) => {
  const { t } = useLanguage();
  const imageUrl = getImages(data)[0]?.url;

  const handleOpen = (e) => {
    // Ctrl, Maj ou clic du milieu : le navigateur ouvre un nouvel onglet, comme pour tout lien.
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    // La page du projet s'ouvre par-dessus celle-ci (project-overlay.jsx), qui garde ainsi sa position.
    window.history.pushState(null, '', getProjectPath(data.id));
  };

  return (
    <div className="project-card" data-project={data.id}>
      <p className="project-card-title">
        {/* Ce lien couvre toute la fiche. */}
        <a href={getProjectPath(data.id)} className="project-card-open" onClick={handleOpen}>{data.name}</a>
      </p>
      <TechTags names={getTechs(data)} rows={2} className="project-card-techs" />
      <p className="project-card-description">{data.description}</p>
      {/* Ordinateur : la fiche se floute au survol. Mobile, sans survol : une étiquette invite à toucher. */}
      <div className="hover-message">{t.clickMe}</div>
      <div className="tap-hint" aria-hidden="true"><FaHandPointer className="tap-hint-icon" />{t.tapMe}</div>
      {imageUrl && <img src={imageUrl} className="project-card-image" alt={data.name} />}
      {data.github && (
        <a
          href={data.github}
          target="_blank"
          rel="noopener noreferrer"
          className={imageUrl ? 'project-card-github' : 'project-card-link'}
          aria-label={`GitHub : ${data.name}`}
        >
          <FaGithub size={48} className="github-icon" />
        </a>
      )}
    </div>
  );
};

export default ProjectCard;
