import React from 'react';
import { useLanguage } from '../../site/language';

const Footer = ({ isVisible }) => {
  const { t } = useLanguage();
  const className = isVisible ? 'footer-offset' : 'footer-center';

  return (
    <footer className={className}>
      {/* Le serveur et le visiteur peuvent ne pas être dans la même année pendant quelques heures. */}
      <p suppressHydrationWarning>© {new Date().getFullYear()} Raphaël-Mottelet. {t.rights}</p>
    </footer>
  );
}

export default Footer;
