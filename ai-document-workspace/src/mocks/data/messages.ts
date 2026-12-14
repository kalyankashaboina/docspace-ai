import type { ChatMessage } from '../../types/message.types';

export const mockMessages: ChatMessage[] = [
  {
    id: 'msg-001',
    conversationId: 'conv-001',
    role: 'user',
    content:
      'How should we design the RAG architecture for our AI document workspace?',
    createdAt: '2026-11-05T08:30:00.000Z',
    status: 'completed',
  },
  {
    id: 'msg-002',
    conversationId: 'conv-001',
    role: 'assistant',
    content: `I recommend separating document ingestion from retrieval and answer generation.

A scalable architecture can have these stages:

1. **Document ingestion** — validate uploads and extract text.
2. **Chunking** — split extracted content into meaningful sections.
3. **Embedding** — generate vector representations.
4. **Indexing** — store vectors and metadata.
5. **Retrieval** — find relevant chunks for a user question.
6. **Generation** — provide retrieved context to the LLM and generate an answer.

The document should only become READY after indexing has completed successfully.`,
    createdAt: '2026-11-05T08:31:00.000Z',
    status: 'completed',
    citations: [
      {
        id: 'citation-001',
        documentId: 'doc-001',
        documentName: 'RAG Architecture Guide.pdf',
        pageNumber: 4,
        excerpt: 'Document ingestion and retrieval pipeline',
      },
      {
        id: 'citation-002',
        documentId: 'doc-001',
        documentName: 'RAG Architecture Guide.pdf',
        pageNumber: 8,
        excerpt: 'Vector indexing and semantic retrieval',
      },
    ],
  },
  {
    id: 'msg-003',
    conversationId: 'conv-001',
    role: 'user',
    content:
      'How do we ensure that users cannot query documents that belong to other users?',
    createdAt: '2026-11-05T08:35:00.000Z',
    status: 'completed',
  },
  {
    id: 'msg-004',
    conversationId: 'conv-001',
    role: 'assistant',
    content: `Tenant isolation must be enforced at the backend.

- Associate every document with its owner or tenant.
- Apply authorization filters during retrieval.
- Never trust document IDs supplied by the frontend.
- Validate access before returning source citations.

Filtering only in the frontend is not a security boundary.`,
    createdAt: '2026-11-05T08:36:00.000Z',
    status: 'completed',
  },
  {
    id: 'msg-005',
    conversationId: 'conv-002',
    role: 'user',
    content: 'How does cookie-based JWT authentication work with FastAPI?',
    createdAt: '2026-11-04T09:00:00.000Z',
    status: 'completed',
  },
  {
    id: 'msg-006',
    conversationId: 'conv-002',
    role: 'assistant',
    content: `The backend issues a JWT after successful authentication and stores it in an HttpOnly cookie.

The browser sends that cookie with subsequent requests when credentials are included.

For production, configure Secure, HttpOnly and an appropriate SameSite policy. Also consider CSRF protection depending on your deployment and cookie strategy.`,
    createdAt: '2026-11-04T09:01:00.000Z',
    status: 'completed',
  },
];
