import { configureStore } from '@reduxjs/toolkit';

import { baseApi } from './api/baseApi';

import uiReducer from './slices/uiSlice';
import chatReducer from './slices/chatSlice';
import providerReducer from './slices/providerSlice';

export const store = configureStore({
  reducer: {
    [baseApi.reducerPath]: baseApi.reducer,

    ui: uiReducer,
    chat: chatReducer,
    provider: providerReducer,
  },

  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware().concat(baseApi.middleware),

  devTools: import.meta.env.DEV,
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
