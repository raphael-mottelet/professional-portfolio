import nextPlugin from '@next/eslint-plugin-next';
import reactHooks from 'eslint-plugin-react-hooks';
import react from 'eslint-plugin-react';

export default [
  { ignores: ['.next/**', 'node_modules/**'] },
  {
    files: ['**/*.{js,jsx,mjs}'],
    settings: { react: { version: 'detect' } },
    plugins: { '@next/next': nextPlugin, 'react-hooks': reactHooks, react },
    languageOptions: {
      ecmaVersion: 'latest',
      sourceType: 'module',
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
    rules: {
      ...nextPlugin.configs.recommended.rules,
      ...nextPlugin.configs['core-web-vitals'].rules,
      'react/jsx-uses-vars': 'error',
      'react/jsx-no-undef': 'error',
      'react/no-unknown-property': 'error',
      'react/jsx-key': 'error',
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'warn',
      'no-const-assign': 'error',
      'no-import-assign': 'error',
      // Les images gardent la balise <img> et le CSS de l'ancien front.
      '@next/next/no-img-element': 'off',
    },
  },
];
