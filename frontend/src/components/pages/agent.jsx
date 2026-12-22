'use client';

import React, { useEffect, useRef, useState } from 'react';
import Navbar from './navbar';
import LateralPanel from './lateral_panel';
import { askAgent, fetchAgentHistory } from '../../api/site-api';
import { useLanguage } from '../../site/language';
import { usePanel } from './use-lateral-panel';

const Agent = () => {
  const { t, language } = useLanguage();
  const [userInput, setUserInput] = useState('');
  const [conversation, setConversation] = useState([]);
  const [waiting, setWaiting] = useState(false);
  const boxRef = useRef(null);
  const { panelVisible, handleTogglePanel, panelClass } = usePanel();

  const handleInputChange = (e) => {
    setUserInput(e.target.value);
  };

  // Les échanges précédents, depuis la même adresse IP, reviennent avant toute nouvelle question.
  useEffect(() => {
    let cancelled = false;
    fetchAgentHistory()
      .then((response) => (response.ok ? response.json() : { history: [] }))
      .then(({ history }) => {
        if (cancelled || !history?.length) return;
        const previous = history.flatMap((row) => [
          { role: 'user', content: row.question },
          { role: 'assistant', content: row.answer, translations: row.translations },
        ]);
        setConversation((current) => [...previous, ...current]);
      })
      .catch(() => {
        // Sans historique, l'agent fonctionne normalement.
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // La dernière réponse reste visible.
  useEffect(() => {
    if (conversation.length) boxRef.current.scrollTop = boxRef.current.scrollHeight;
  }, [conversation, waiting]);

  const getAnswer = async (question) => {
    try {
      const response = await askAgent({ question, language });
      const data = await response.json();
      if (response.ok) return { content: data.answer, translations: data.translations };
      if (response.status === 429) return { error: 'tooMany' };
      if (!data.code) return { error: 'failed' };
      return { error: data.code === 'captcha' ? 'captcha' : 'blocked' };
    } catch (error) {
      console.error('Error asking the agent:', error);
      return { error: 'failed' };
    }
  };

  // Les réponses déjà affichées suivent le bouton de langue ; les questions restent telles que tapées.
  const getText = (msg) => (msg.error ? t.agentErrors[msg.error] : msg.translations?.[language] ?? msg.content);

  const handleSendMessage = async () => {
    if (userInput.trim() === '' || waiting) return;

    const newMessage = {
      role: 'user',
      content: userInput,
    };

    setConversation((prevConversation) => [...prevConversation, newMessage]);
    setUserInput('');
    setWaiting(true);
    const answer = await getAnswer(userInput.trim());
    setConversation((prevConversation) => [...prevConversation, { role: 'assistant', ...answer }]);
    setWaiting(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.nativeEvent.isComposing) handleSendMessage();
  };

  return (
    <div className={`content-container-main ${panelClass}`}>
      <Navbar togglePanel={handleTogglePanel} isVisible={panelVisible} />
      <LateralPanel isVisible={panelVisible} />
      <div className={`content-container ${panelVisible ? 'panel-visible' : 'panel-hidden'}`}>
        <div className="chat-container">
          <div className="chat-box" ref={boxRef} aria-live="polite">
            <div className="agent-title">{t.agentTitle}</div>
            <div className="agent-description">{t.agentDescription}</div>
            {conversation && conversation.map((msg, index) => (
              <div key={index} className={`chat-message ${msg.role}`}>
                {getText(msg)}
              </div>
            ))}
            {waiting && <div className="chat-message assistant waiting">{t.agentThinking}</div>}
          </div>
          <div className="chat-input">
            <input 
              type="text" 
              value={userInput} 
              onChange={handleInputChange} 
              onKeyDown={handleKeyDown}
              maxLength={300}
              placeholder={t.agentPlaceholder} 
            />
            <button onClick={handleSendMessage} disabled={waiting}>{t.send}</button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Agent;
