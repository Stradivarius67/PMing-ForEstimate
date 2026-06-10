/* eslint-env node */
module.exports = {
  root: true,
  env: { browser: true, es2022: true },
  extends: [
    'eslint:recommended',
    'plugin:@typescript-eslint/recommended',
    'plugin:react-hooks/recommended',
    'prettier',
  ],
  parser: '@typescript-eslint/parser',
  parserOptions: { ecmaVersion: 'latest', sourceType: 'module' },
  plugins: ['@typescript-eslint', 'react-refresh'],
  ignorePatterns: ['dist', 'node_modules', '.eslintrc.cjs'],
  rules: {
    'react-refresh/only-export-components': ['warn', { allowConstantExport: true }],
  },
  overrides: [
    {
      // Файлы-утилиты: реестр виджетов, контекст и общие хелперы намеренно
      // экспортируют не-компоненты — правило Fast Refresh здесь неприменимо.
      files: [
        'src/widgets/registry.tsx',
        'src/filters/FiltersContext.tsx',
        'src/auth/AuthContext.tsx',
        'src/components/widgets/shared.tsx',
      ],
      rules: { 'react-refresh/only-export-components': 'off' },
    },
  ],
};
