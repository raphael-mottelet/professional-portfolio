'use client';

import React from 'react';
import { useLanguage } from '../../../../site/language';

const ToggleButton = ({ handleToggle, isOff }) => {
  const { t } = useLanguage();

  return (
    <div className={`toggle-button ${isOff ? 'off' : 'on'}`} onClick={handleToggle}>
      <div className="button"></div>
      <div className="tooltip">{isOff ? t.panelOff : t.panelOn}</div>
    </div>
  );
};

export default ToggleButton;
