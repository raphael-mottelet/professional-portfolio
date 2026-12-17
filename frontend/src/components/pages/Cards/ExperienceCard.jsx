import React from 'react';
import { useLanguage } from '../../../lib/language';
import { toImageUrl } from '../../../lib/image-url';

const ExperienceCard = ({ data }) => {
  const { t } = useLanguage();

  const imageUrl = toImageUrl(data.imageSrc);

  return (
    <div className='card'>
      <p className="card-date">{data.date}</p>
      <p className="card-title">{data.title}</p>
      <p className="card-status">{data.status}</p>
      <p className="card-description">{data.description}</p>
      <p className="card-location">{t.location} {data.location}</p>
      <img src={imageUrl} alt={data.title} className="card-image" />
    </div>
  );
};

export default ExperienceCard;
