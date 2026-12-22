import { useEffect, useState } from 'react';

// Tablette : entre les media queries mobiles (750 px) et tablette (1400 px, iPad Pro à l'horizontale compris) du CSS.
const TABLET = '(min-width: 751px) and (max-width: 1400px)';

// Panneau latéral ouvert par défaut sur tablette ; fermé sur mobile, pour laisser toute la largeur au contenu,
// et sur ordinateur (barre du haut seule).
// ready passe à true une fois l'écran connu : avant, rien n'est animé.
export const usePanel = () => {
  const [panelVisible, setPanelVisible] = useState(false);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setPanelVisible(window.matchMedia(TABLET).matches);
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
