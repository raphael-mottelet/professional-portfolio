'use client';

import { useEffect } from 'react';
import { usePathname } from 'next/navigation';
import { recordView, startVisits } from './visits-tracker';

// Mesure du trafic, et lien piège pour les robots qui suivent tous les liens.
const Visits = () => {
  const pathname = usePathname();

  useEffect(() => startVisits(), []);

  useEffect(() => {
    recordView();
  }, [pathname]);

  return <a className="trap-link" href="/trap" rel="nofollow" tabIndex={-1} aria-hidden="true">archive</a>;
};

export default Visits;
