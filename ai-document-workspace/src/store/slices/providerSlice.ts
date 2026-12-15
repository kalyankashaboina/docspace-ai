import { createSlice, type PayloadAction } from '@reduxjs/toolkit';

export type AIProvider =
  'openai' | 'azure-openai' | 'grok' | 'groq' | 'gemini' | 'anthropic';

interface ProviderState {
  selectedProvider: AIProvider | null;
  selectedModel: string | null;
  isProviderConfigured: boolean;
  hasSkippedSetup: boolean;
}

const initialState: ProviderState = {
  selectedProvider: null,
  selectedModel: null,
  isProviderConfigured: false,
  hasSkippedSetup: false,
};

const providerSlice = createSlice({
  name: 'provider',
  initialState,
  reducers: {
    setSelectedProvider: (state, action: PayloadAction<AIProvider | null>) => {
      state.selectedProvider = action.payload;
      state.selectedModel = null;
    },

    setSelectedModel: (state, action: PayloadAction<string | null>) => {
      state.selectedModel = action.payload;
    },

    setProviderConfigured: (state, action: PayloadAction<boolean>) => {
      state.isProviderConfigured = action.payload;
      state.hasSkippedSetup = false;
    },

    skipProviderSetup: (state) => {
      state.hasSkippedSetup = true;
      state.isProviderConfigured = false;
    },

    resetProviderSetup: (state) => {
      state.selectedProvider = null;
      state.selectedModel = null;
      state.isProviderConfigured = false;
      state.hasSkippedSetup = false;
    },
  },
});

export const {
  setSelectedProvider,
  setSelectedModel,
  setProviderConfigured,
  skipProviderSetup,
  resetProviderSetup,
} = providerSlice.actions;

export default providerSlice.reducer;
