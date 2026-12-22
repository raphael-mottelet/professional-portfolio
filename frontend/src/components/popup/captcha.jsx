'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { fetchChallenge, verifyCaptcha } from '../../api/site-api';
import { registerCaptcha, setPass, solve } from './captcha-pass';
import { useLanguage } from '../../site/language';

const wait = (ms) => new Promise(resolve => setTimeout(resolve, ms));

// Fenêtre « Je ne suis pas un robot », ouverte seulement quand le backend la demande.
const Captcha = () => {
  const { t } = useLanguage();
  const [state, setState] = useState('ready');
  const dialogRef = useRef(null);
  const websiteRef = useRef(null);
  const resolveRef = useRef(null);
  const challengeRef = useRef(null);

  const prepare = () => {
    challengeRef.current = { since: Date.now(), response: fetchChallenge() };
    // L'erreur éventuelle est traitée au moment de cocher.
    challengeRef.current.response.catch(() => {});
  };

  useEffect(() => registerCaptcha((resolve) => {
    resolveRef.current = resolve;
    setState('ready');
    prepare();
    dialogRef.current.showModal();
  }), []);

  const finish = useCallback((success) => {
    resolveRef.current?.(success);
    resolveRef.current = null;
    dialogRef.current.close();
  }, []);

  const handleCheck = async () => {
    setState('checking');
    try {
      const { since, response } = challengeRef.current;
      const challenge = await (await response).json();
      const number = await solve(challenge);
      await wait(Math.max(0, 2000 - (Date.now() - since)));
      const { salt, target, signature } = challenge;
      const result = await verifyCaptcha({ salt, target, signature, number, website: websiteRef.current.value, automated: navigator.webdriver === true });
      if (!result.ok) throw new Error('Captcha refusé');
      setPass((await result.json()).pass);
      setState('done');
      await wait(500);
      finish(true);
    } catch (error) {
      console.error(error);
      setState('failed');
      prepare();
    }
  };

  return (
    <dialog className="captcha" ref={dialogRef} aria-labelledby="captcha-title" onCancel={(e) => { e.preventDefault(); finish(false); }}>
      <p id="captcha-title" className="captcha-title">{t.captcha.title}</p>
      <p>{t.captcha.description}</p>
      <label className="captcha-check">
        <input type="checkbox" checked={state === 'checking' || state === 'done'} disabled={state === 'checking' || state === 'done'} onChange={handleCheck} />
        <span>{t.captcha.label}</span>
      </label>
      {/* Invisible : seul un robot le remplit. */}
      <input className="captcha-website" ref={websiteRef} type="text" name="website" tabIndex={-1} autoComplete="off" aria-hidden="true" />
      <p className="captcha-state" role="status">{t.captcha[state]}</p>
      <button type="button" onClick={() => finish(false)}>{t.captcha.cancel}</button>
    </dialog>
  );
};

export default Captcha;
