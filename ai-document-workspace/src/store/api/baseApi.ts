import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';

import env from '../../config/env';

export const baseApi = createApi({
  reducerPath: 'api',

  baseQuery: fetchBaseQuery({
    baseUrl: env.API_BASE_URL,
    credentials: 'include',
  }),

  tagTypes: ['User', 'Conversation', 'Message', 'Document', 'Provider'],

  endpoints: () => ({}),
});
