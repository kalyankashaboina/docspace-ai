import { baseApi } from './baseApi';

export interface BackendArtifact {
  id: string;
  user_id: string;
  conversation_id: string | null;
  filename: string;
  mime_type: string;
  file_size: number;
  created_at: string;
}

export interface ApiResponse<T> {
  status: string;
  message: string;
  data: T;
}

function downloadResponseHandler(response: Response): Promise<Blob> {
  return response.blob();
}

export const artifactApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getArtifacts: builder.query<ApiResponse<BackendArtifact[]>, void>({
      query: () => '/artifacts/',
      providesTags: (result) => [
        { type: 'Artifact', id: 'LIST' },
        ...(result?.data ?? []).map(({ id }) => ({
          type: 'Artifact' as const,
          id,
        })),
      ],
    }),

    createArtifact: builder.mutation<
      ApiResponse<BackendArtifact>,
      { file: File; conversationId?: string }
    >({
      query: ({ file, conversationId }) => {
        const body = new FormData();
        body.append('file', file);
        if (conversationId) body.append('conversation_id', conversationId);
        return { url: '/artifacts/', method: 'POST', body };
      },
      invalidatesTags: [{ type: 'Artifact', id: 'LIST' }],
    }),

    renameArtifact: builder.mutation<
      ApiResponse<BackendArtifact>,
      { artifactId: string; title: string }
    >({
      query: ({ artifactId, title }) => ({
        url: `/artifacts/${encodeURIComponent(artifactId)}`,
        method: 'PATCH',
        body: { title },
      }),
      invalidatesTags: (_result, _error, { artifactId }) => [
        { type: 'Artifact', id: artifactId },
        { type: 'Artifact', id: 'LIST' },
      ],
    }),

    deleteArtifact: builder.mutation<ApiResponse<boolean>, string>({
      query: (artifactId) => ({
        url: `/artifacts/${encodeURIComponent(artifactId)}`,
        method: 'DELETE',
      }),
      invalidatesTags: (_result, _error, artifactId) => [
        { type: 'Artifact', id: artifactId },
        { type: 'Artifact', id: 'LIST' },
      ],
    }),

    downloadArtifact: builder.mutation<Blob, string>({
      query: (artifactId) => ({
        url: `/artifacts/${encodeURIComponent(artifactId)}/download`,
        responseHandler: downloadResponseHandler,
      }),
    }),
  }),
});

export const {
  useGetArtifactsQuery,
  useCreateArtifactMutation,
  useRenameArtifactMutation,
  useDeleteArtifactMutation,
  useDownloadArtifactMutation,
} = artifactApi;
