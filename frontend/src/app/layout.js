import { headers } from 'next/headers';
import { config } from '@fortawesome/fontawesome-svg-core';
import '@fortawesome/fontawesome-svg-core/styles.css';
import { LanguageProvider } from '../site/language';
import { ColorsProvider } from '../site/colors';
import { loadColors, loadContent } from '../api/server/django';
import SiteContent from '../components/site-content';
import Captcha from '../components/popup/captcha';
import Visits from '../components/visits';

// Styles globaux, dans le même ordre que l'ancien front : certaines classes se surchargent.
import '../components/pages/pages-style/roboto-font.css';
import '../components/pages/pages-style/navbar.css';
import '../components/pages/pages-style/search.css';
import '../components/pages/buttons/toggle_button/toggleButton.css';
import '../components/pages/buttons/language_button/languageButton.css';
import '../components/pages/pages-style/lateral_panel.css';
import '../components/pages/pages-style/homepage.css';
import '../components/pages/Cards/cards-css/experience-card.css';
import '../components/pages/Cards/cards-css/presentation.css';
import '../components/pages/Cards/cards-css/presentation-scroll-animation.css';
import '../components/pages/Cards/Timelines/education-timeline/timeline.css';
import '../components/pages/Cards/cards-css/project-card.css';
import '../components/pages/Cards/cards-css/project-filters.css';
import '../components/pages/Cards/cards-css/social-card.css';
import '../components/pages/pages-style/project-page.css';
import '../components/pages/pages-style/project-open-animation.css';
import '../components/pages/pages-style/footer.css';
import '../components/pages/pages-style/agent.css';
import '../components/pages/pages-style/legal-notice.css';
import '../components/popup/captcha.css';

config.autoAddCss = false;

export const metadata = {
  title: 'mottelet.dev',
  description: 'Bienvenue sur mon portfolio et CV numérique',
  manifest: '/manifest.json',
  // Logo du site partout : onglet, écran d'accueil d'un téléphone, appli installée (manifest.json).
  icons: {
    icon: [
      { url: '/favicon.ico', sizes: '48x48' },
      { url: '/logo.svg', type: 'image/svg+xml' },
      { url: '/logo192.png', sizes: '192x192', type: 'image/png' },
    ],
    apple: '/apple-touch-icon.png',
  },
};

export const viewport = { themeColor: '#000000' };

export default async function RootLayout({ children }) {
  const visitor = await headers();
  const [content, { project_page: projectColor, ...colors }] = await Promise.all([loadContent(visitor), loadColors(visitor)]);

  return (
    <html lang="fr" style={projectColor && { '--project-color': projectColor }}>
      <body>
        <noscript>You need to enable JavaScript to run this app.</noscript>
        <SiteContent content={content} />
        <LanguageProvider>
          <ColorsProvider colors={colors}>{children}</ColorsProvider>
          <Captcha />
        </LanguageProvider>
        <Visits />
      </body>
    </html>
  );
}
