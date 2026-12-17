import React from 'react';
import { toImageUrl } from '../../../lib/image-url';

const SocialLink = ({ data, isInline }) => {

  const iconUrl = toImageUrl(data.iconSrc);

  return (
    <div className={`social-card ${isInline ? 'inline' : ''}`}>
      <a href={data.link} className="social-card-content">
        <img className='social-iconSrc' src={iconUrl} alt={data.name} />
        <p className="social-card-name">{data.name}</p>
      </a>
    </div>
  );
};

export default SocialLink;
