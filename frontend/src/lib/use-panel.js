import { useEffect, useState } from 'react';

// Même limite que les media queries mobiles du CSS.
const MOBILE = '(max-width: 750px)';

// Panneau latéral fermé par défaut sur ordinateur et tablette (barre du haut seule), ouvert sur mobile.
// ready passe à true une fois l'écran connu : avant, rien n'est animé.
export const usePanel = () => {
  const [panelVisible, setPanelVisible] = useState(false);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setPanelVisible(window.matchMedia(MOBILE).matches);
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
