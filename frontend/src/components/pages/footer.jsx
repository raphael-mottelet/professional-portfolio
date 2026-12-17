import React from 'react';
import { useLanguage } from '../../lib/language';

const Footer = ({ isVisible }) => {
  const { t } = useLanguage();
  const className = isVisible ? 'footer-offset' : 'footer-center';

  return (
    <footer className={className}>
      <p>© 2024 Raphaël-Mottelet. {t.rights}</p>
    </footer>
  );
}

export default Footer;
