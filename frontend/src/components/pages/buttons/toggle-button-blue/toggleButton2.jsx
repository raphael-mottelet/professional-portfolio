'use client';

import React, { useState } from 'react';
import { useLanguage } from '../../../../site/language';
import './toggleButton2.css';

const ToggleButton = ({ handleToggle }) => {
  const { t } = useLanguage();
  const [isOn, setIsOn] = useState(false);

  const handleClick = () => {
    setIsOn(prevState => !prevState);
    handleToggle(!isOn);
  };

  return (
    <div className={`toggle-button ${isOn ? 'off' : 'on'}`} onClick={handleClick}>
      <div className="button"></div>
      <div className="tooltip">{isOn ? t.panelOff : t.panelOn}</div>
    </div>
  );
};

export default ToggleButton;
