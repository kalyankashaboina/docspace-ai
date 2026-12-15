import { baseApi } from './baseApi';

export interface ProviderConfig {
  provider:
    'openai' | 'azure-openai' | 'grok' | 'groq' | 'gemini' | 'anthropic';
  deployment_name: string;
  endpoint: string;
  api_version: string;
  is_configured: true;
}

export interface ApiResponse<T> {
  status: string;
  message: string;
  data: T;
}

export interface SaveProviderConfigRequest {
  provider:
    'openai' | 'azure-openai' | 'grok' | 'groq' | 'gemini' | 'anthropic';
  deployment_name: string;
  endpoint: string;
  api_version: string;
  api_key?: string;
}

export const providerApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getProviderConfig: builder.query<ApiResponse<ProviderConfig | null>, void>({
      query: () => ({
        url: '/user/provider',
        method: 'GET',
      }),
      providesTags: ['Provider'],
    }),

    saveProviderConfig: builder.mutation<
      ApiResponse<ProviderConfig>,
      SaveProviderConfigRequest
    >({
      query: (body) => ({
        url: '/user/provider',
        method: 'PUT',
        body,
      }),
      invalidatesTags: ['Provider'],
    }),

    deleteProviderConfig: builder.mutation<ApiResponse<boolean>, void>({
      query: () => ({
        url: '/user/provider',
        method: 'DELETE',
      }),
      invalidatesTags: ['Provider'],
    }),
  }),
});

export const {
  useGetProviderConfigQuery,
  useSaveProviderConfigMutation,
  useDeleteProviderConfigMutation,
} = providerApi;
