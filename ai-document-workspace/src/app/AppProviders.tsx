import { useLayoutEffect, useMemo, type ReactNode } from 'react';
import { CssBaseline, ThemeProvider, useMediaQuery } from '@mui/material';
import { Provider } from 'react-redux';

import { store } from '../store/store';
import { useAppSelector } from '../store/hooks';
import { getAppTheme } from '../theme/theme';

interface AppProvidersProps {
  children: ReactNode;
}

function DynamicThemeProvider({ children }: AppProvidersProps) {
  const themePreference = useAppSelector((state) => state.ui.themePreference);

  const prefersDarkMode = useMediaQuery('(prefers-color-scheme: dark)');

  const mode =
    themePreference === 'system'
      ? prefersDarkMode
        ? 'dark'
        : 'light'
      : themePreference;

  const theme = useMemo(() => getAppTheme(mode), [mode]);

  useLayoutEffect(() => {
    document.body.dataset.theme = mode;
  }, [mode]);

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      {children}
    </ThemeProvider>
  );
}

function AppProviders({ children }: AppProvidersProps) {
  return (
    <Provider store={store}>
      <DynamicThemeProvider>{children}</DynamicThemeProvider>
    </Provider>
  );
}

export default AppProviders;
