import { useEffect, useState } from 'react';

// Mobile et tablette : même limite que les media queries tablette du CSS (1400 px, iPad Pro à l'horizontale compris).
const MOBILE_OR_TABLET = '(max-width: 1400px)';

// Panneau latéral ouvert par défaut sur mobile et tablette, fermé sur ordinateur (barre du haut seule).
// ready passe à true une fois l'écran connu : avant, rien n'est animé.
export const usePanel = () => {
  const [panelVisible, setPanelVisible] = useState(false);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setPanelVisible(window.matchMedia(MOBILE_OR_TABLET).matches);
    // Deux images plus tard, la bonne disposition est affichée : les animations peuvent reprendre.
    let frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(() => setReady(true));
    });
    return () => cancelAnimationFrame(frame);
  }, []);

  const handleTogglePanel = () => {
    setPanelVisible(!panelVisible);
  };

  return { panelVisible, handleTogglePanel, panelClass: ready ? '' : 'panel-preparing' };
};
