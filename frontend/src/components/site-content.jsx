'use client';

import { setSiteContent } from '../site/content';

// Range le contenu reçu avec la page avant que les écrans ne le lisent.
const SiteContent = ({ content }) => {
  if (typeof window !== 'undefined') setSiteContent(content);
  return null;
};

export default SiteContent;
