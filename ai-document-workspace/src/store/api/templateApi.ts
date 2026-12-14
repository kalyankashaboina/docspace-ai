import { baseApi } from './baseApi';

export interface BackendTemplate {
  id: string;
  name: string;
  description: string;
  category: string;
  is_featured: boolean;
  prompt: string;
}

export interface ApiResponse<T> {
  status: string;
  message: string;
  data: T;
}

export const templateApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getTemplates: builder.query<ApiResponse<BackendTemplate[]>, void>({
      query: () => '/templates/',
      providesTags: ['Template'],
    }),

    getTemplate: builder.query<ApiResponse<BackendTemplate>, string>({
      query: (templateId) => `/templates/${encodeURIComponent(templateId)}`,
      providesTags: (_result, _error, templateId) => [
        { type: 'Template', id: templateId },
      ],
    }),
  }),
});

export const { useGetTemplatesQuery, useGetTemplateQuery } = templateApi;
