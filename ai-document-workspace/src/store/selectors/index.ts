import type { RootState } from '../store';

// UI selectors
export const selectThemePreference = (state: RootState) =>
  state.ui.themePreference;

export const selectSidebarCollapsed = (state: RootState) =>
  state.ui.sidebarCollapsed;

// Chat selectors
export const selectActiveConversationId = (state: RootState) =>
  state.chat.activeConversationId;

export const selectIsNewConversation = (state: RootState) =>
  state.chat.isNewConversation;

export const selectIsConversationSearchOpen = (state: RootState) =>
  state.chat.isConversationSearchOpen;

// Provider selectors
export const selectSelectedProvider = (state: RootState) =>
  state.provider.selectedProvider;

export const selectSelectedModel = (state: RootState) =>
  state.provider.selectedModel;

export const selectIsProviderConfigured = (state: RootState) =>
  state.provider.isProviderConfigured;

export const selectHasSkippedProviderSetup = (state: RootState) =>
  state.provider.hasSkippedSetup;
