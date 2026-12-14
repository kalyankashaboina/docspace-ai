import type { PaletteMode } from '@mui/material';

export const getPalette = (mode: PaletteMode) => ({
  mode,

  primary: {
    main: '#635BFF',
    light: '#8B85FF',
    dark: '#4941D5',
    contrastText: '#FFFFFF',
  },

  secondary: {
    main: '#64748B',
    light: '#94A3B8',
    dark: '#475569',
    contrastText: '#FFFFFF',
  },

  success: {
    main: '#16A34A',
  },

  warning: {
    main: '#D97706',
  },

  error: {
    main: '#DC2626',
  },

  info: {
    main: '#0284C7',
  },

  background:
    mode === 'light'
      ? {
          default: '#F7F8FC',
          paper: '#FFFFFF',
        }
      : {
          default: '#101114',
          paper: '#191B20',
        },

  text:
    mode === 'light'
      ? {
          primary: '#171923',
          secondary: '#667085',
        }
      : {
          primary: '#F1F2F5',
          secondary: '#A0A5B1',
        },

  divider: mode === 'light' ? '#E7EAF0' : '#30333B',
});
