import { baseApi } from './baseApi';

// ============================================================
// API TYPES
// ============================================================

export interface BackendConversation {
  id: string;
  user_id: string;
  title: string;
}

export interface BackendMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
}

export interface ApiResponse<T = unknown> {
  status: string;
  message: string;
  data: T;
}

export interface CreateConversationRequest {
  title?: string;
}

export interface UpdateConversationRequest {
  title: string;
}

export interface UpdateMessageRequest {
  content: string;
}

export interface CreateMessageRequest {
  content: string;
}

export interface UploadDocumentRequest {
  file: File;
}

export interface UploadDocumentResponse {
  document: {
    id: string;
  };
}

// ============================================================
// CONVERSATION + MESSAGE API
//
// Important:
// - No transformResponse is used in this file.
// - Every endpoint returns the backend response as-is.
// - Response envelope and backend field names are preserved.
// - Components/services are responsible for reading response.data
//   and mapping backend models to frontend UI models.
// ============================================================

export const conversationApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    uploadDocument: builder.mutation<
      ApiResponse<UploadDocumentResponse>,
      UploadDocumentRequest
    >({
      query: ({ file }) => {
        const body = new FormData();
        body.append('file', file);

        return {
          url: '/documents/',
          method: 'POST',
          body,
        };
      },
      invalidatesTags: [{ type: 'Document', id: 'LIST' }],
    }),

    // -------------------- CONVERSATIONS --------------------

    getConversations: builder.query<
      ApiResponse<BackendConversation[]>,
      { search?: string } | void
    >({
      query: (params) => ({
        url: '/conversations/',
        method: 'GET',
        params: params?.search ? { search: params.search } : undefined,
      }),
      providesTags: (result) => [
        { type: 'Conversation', id: 'LIST' },
        ...(result?.data ?? []).map(({ id }) => ({
          type: 'Conversation' as const,
          id,
        })),
      ],
    }),

    createConversation: builder.mutation<
      ApiResponse<BackendConversation>,
      CreateConversationRequest
    >({
      query: (body) => ({
        url: '/conversations/',
        method: 'POST',
        body,
      }),
      invalidatesTags: [{ type: 'Conversation', id: 'LIST' }],
    }),

    updateConversation: builder.mutation<
      ApiResponse<BackendConversation>,
      { conversationId: string; body: UpdateConversationRequest }
    >({
      query: ({ conversationId, body }) => ({
        url: `/conversations/${encodeURIComponent(conversationId)}/`,
        method: 'PATCH',
        body,
      }),
      invalidatesTags: (_result, _error, { conversationId }) => [
        { type: 'Conversation', id: conversationId },
        { type: 'Conversation', id: 'LIST' },
      ],
    }),

    deleteConversation: builder.mutation<ApiResponse<unknown>, string>({
      query: (conversationId) => ({
        url: `/conversations/${encodeURIComponent(conversationId)}/`,
        method: 'DELETE',
      }),
      invalidatesTags: (_result, _error, conversationId) => [
        { type: 'Conversation', id: conversationId },
        { type: 'Conversation', id: 'LIST' },
        { type: 'Message', id: conversationId },
      ],
    }),

    // ----------------------- MESSAGES ----------------------

    getConversationMessages: builder.query<
      ApiResponse<BackendMessage[]>,
      string
    >({
      query: (conversationId) => ({
        url: `/conversations/${encodeURIComponent(conversationId)}/messages/`,
        method: 'GET',
      }),
      providesTags: (_result, _error, conversationId) => [
        { type: 'Message', id: conversationId },
      ],
    }),

    createMessage: builder.mutation<
      ApiResponse<BackendMessage>,
      { conversationId: string; body: CreateMessageRequest }
    >({
      query: ({ conversationId, body }) => ({
        url: `/conversations/${encodeURIComponent(conversationId)}/messages/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: (_result, _error, { conversationId }) => [
        { type: 'Message', id: conversationId },
        { type: 'Conversation', id: conversationId },
        { type: 'Conversation', id: 'LIST' },
      ],
    }),

    updateMessage: builder.mutation<
      ApiResponse<BackendMessage>,
      {
        conversationId: string;
        messageId: string;
        body: UpdateMessageRequest;
      }
    >({
      query: ({ conversationId, messageId, body }) => ({
        url: `/conversations/${encodeURIComponent(conversationId)}/messages/${encodeURIComponent(messageId)}/`,
        method: 'PATCH',
        body,
      }),
      invalidatesTags: (_result, _error, { conversationId }) => [
        { type: 'Message', id: conversationId },
        { type: 'Conversation', id: conversationId },
        { type: 'Conversation', id: 'LIST' },
      ],
    }),

    deleteMessage: builder.mutation<
      ApiResponse<unknown>,
      { conversationId: string; messageId: string }
    >({
      query: ({ conversationId, messageId }) => ({
        url: `/conversations/${encodeURIComponent(conversationId)}/messages/${encodeURIComponent(messageId)}/`,
        method: 'DELETE',
      }),
      invalidatesTags: (_result, _error, { conversationId }) => [
        { type: 'Message', id: conversationId },
      ],
    }),
  }),
  overrideExisting: false,
});

// ============================================================
// GENERATED HOOKS
// ============================================================

export const {
  useUploadDocumentMutation,
  useGetConversationsQuery,
  useCreateConversationMutation,
  useUpdateConversationMutation,
  useDeleteConversationMutation,
  useGetConversationMessagesQuery,
  useLazyGetConversationMessagesQuery,
  useCreateMessageMutation,
  useUpdateMessageMutation,
  useDeleteMessageMutation,
} = conversationApi;
