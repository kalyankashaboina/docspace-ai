import { baseApi } from './baseApi';

export interface BackendDocument {
  id: string;
  name: string;
  source_type: 'file' | 'url' | 'text';
  status: 'active' | 'archived';
  ingestion_status?:
    'queued' | 'processing' | 'completed' | 'failed' | 'skipped' | null;
  ingestion_stage?:
    | 'queued'
    | 'loading'
    | 'chunking'
    | 'embedding'
    | 'indexing'
    | 'completed'
    | 'failed'
    | 'skipped'
    | null;
  version: number;
  original_filename: string | null;
  mime_type: string | null;
  file_size: number | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentResponse {
  id: string;
  user_id: string;
  name: string;
  source_type: 'file' | 'url' | 'text';
  status: 'active' | 'archived';
  version: number;
  original_filename: string | null;
  mime_type: string | null;
  file_size: number | null;
  created_at: string;
  updated_at: string;
}

export interface ApiResponse<T> {
  status: string;
  message: string;
  data: T;
}

function downloadResponseHandler(response: Response): Promise<Blob> {
  return response.blob();
}

export const documentApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getDocuments: builder.query<ApiResponse<BackendDocument[]>, void>({
      query: () => '/documents/',
      providesTags: (result) => [
        { type: 'Document', id: 'LIST' },
        ...(result?.data ?? []).map(({ id }) => ({
          type: 'Document' as const,
          id,
        })),
      ],
    }),

    uploadDocumentFile: builder.mutation<
      ApiResponse<{ document: DocumentResponse }>,
      File
    >({
      query: (file) => {
        const body = new FormData();
        body.append('file', file);
        return { url: '/documents/', method: 'POST', body };
      },
      invalidatesTags: [{ type: 'Document', id: 'LIST' }],
    }),

    renameDocument: builder.mutation<
      ApiResponse<DocumentResponse>,
      { documentId: string; name: string }
    >({
      query: ({ documentId, name }) => ({
        url: `/documents/${encodeURIComponent(documentId)}`,
        method: 'PATCH',
        body: { name },
      }),
      invalidatesTags: (_result, _error, { documentId }) => [
        { type: 'Document', id: documentId },
        { type: 'Document', id: 'LIST' },
      ],
    }),

    deleteDocument: builder.mutation<ApiResponse<boolean>, string>({
      query: (documentId) => ({
        url: `/documents/${encodeURIComponent(documentId)}`,
        method: 'DELETE',
      }),
      invalidatesTags: (_result, _error, documentId) => [
        { type: 'Document', id: documentId },
        { type: 'Document', id: 'LIST' },
      ],
    }),

    downloadDocument: builder.mutation<Blob, string>({
      query: (documentId) => ({
        url: `/documents/${encodeURIComponent(documentId)}/download`,
        responseHandler: downloadResponseHandler,
      }),
    }),
  }),
});

export const {
  useGetDocumentsQuery,
  useUploadDocumentFileMutation,
  useRenameDocumentMutation,
  useDeleteDocumentMutation,
  useDownloadDocumentMutation,
} = documentApi;
