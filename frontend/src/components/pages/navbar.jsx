import ToggleButton from './buttons/toggle_button/toggleButton';
import SearchBar from './search-bar';
import LanguageButton from './buttons/language_button/languageButton';
import React from 'react';
import { useLanguage } from '../../site/language';

const Navbar = ({ togglePanel, isVisible }) => {
    const { t } = useLanguage();
    const navbarClass = `navbar ${isVisible ? 'visible' : 'hidden'}`;

    return (
        <nav className={navbarClass}>
            <div className="logo navbar-item">
                {/* Lien classique : il recharge la page, comme dans l'ancien front. */}
                {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
                <a href="/" aria-label={t.home}>
                    <img src="/logo.svg" alt="" className="logo-image" />
                    <span className="tooltip">{t.home}</span>
                </a>
            </div>
            <div className="home navbar-item">
                <ToggleButton handleToggle={togglePanel} isOff={!isVisible} />
            </div>
            <div className="language navbar-item">
                <LanguageButton />
            </div>
            <SearchBar />
        </nav>
    );
};

export default Navbar;
