import { createSlice, type PayloadAction } from '@reduxjs/toolkit';
import type { PaletteMode } from '@mui/material';

export type ThemePreference = PaletteMode | 'system';

interface UIState {
  themePreference: ThemePreference;
  sidebarCollapsed: boolean;
}

const getInitialTheme = (): ThemePreference => {
  const savedTheme = localStorage.getItem('themePreference');

  if (
    savedTheme === 'light' ||
    savedTheme === 'dark' ||
    savedTheme === 'system'
  ) {
    return savedTheme;
  }

  return 'system';
};

const initialState: UIState = {
  themePreference: getInitialTheme(),
  sidebarCollapsed: false,
};

const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    setThemePreference: (state, action: PayloadAction<ThemePreference>) => {
      state.themePreference = action.payload;
      localStorage.setItem('themePreference', action.payload);
    },

    toggleSidebar: (state) => {
      state.sidebarCollapsed = !state.sidebarCollapsed;
    },

    setSidebarCollapsed: (state, action: PayloadAction<boolean>) => {
      state.sidebarCollapsed = action.payload;
    },
  },
});

export const { setThemePreference, toggleSidebar, setSidebarCollapsed } =
  uiSlice.actions;

export default uiSlice.reducer;
