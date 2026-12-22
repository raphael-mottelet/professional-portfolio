import React from 'react';
import Link from 'next/link';
import { useLanguage } from '../../site/language';

const Footer = ({ isVisible }) => {
  const { t } = useLanguage();
  const className = isVisible ? 'footer-offset' : 'footer-center';

  return (
    <footer className={className}>
      {/* Le serveur et le visiteur peuvent ne pas être dans la même année pendant quelques heures. */}
      <p suppressHydrationWarning>
        © {new Date().getFullYear()} Raphaël-Mottelet. {t.rights}
        <span className="footer-separator" aria-hidden="true">·</span>
        <Link className="footer-legal-link" href="/mentions-legales">{t.legalNotice}</Link>
      </p>
    </footer>
  );
}

export default Footer;
