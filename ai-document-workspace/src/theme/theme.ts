import { createTheme } from '@mui/material/styles';
import type { PaletteMode } from '@mui/material';

import { getPalette } from './palette';
import { typography } from './typography';

export const getAppTheme = (mode: PaletteMode) =>
  createTheme({
    palette: getPalette(mode),

    typography,

    shape: {
      borderRadius: 10,
    },

    components: {
      MuiCssBaseline: {
        styleOverrides: {
          body: {
            margin: 0,
            minHeight: '100vh',
          },
        },
      },

      MuiButton: {
        defaultProps: {
          disableElevation: true,
        },

        styleOverrides: {
          root: {
            borderRadius: 10,
            textTransform: 'none',
            fontWeight: 600,
            minHeight: 38,
          },
        },
      },

      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            borderRadius: 10,
          },
        },
      },

      MuiPaper: {
        styleOverrides: {
          root: {
            backgroundImage: 'none',
          },
        },
      },

      MuiCard: {
        styleOverrides: {
          root: {
            border: '1px solid',
            borderColor: 'divider',
            boxShadow: 'none',
            borderRadius: 12,
          },
        },
      },
    },
  });
