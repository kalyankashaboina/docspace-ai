import type { Conversation } from '../../types/conversation.types';

export const mockConversations: Conversation[] = [
  {
    id: 'conv-001',
    title: 'RAG architecture for document workspace',
    preview: 'How should we structure document ingestion and retrieval?',
    createdAt: '2026-11-05T08:30:00.000Z',
    updatedAt: '2026-11-05T10:45:00.000Z',
    messageCount: 12,
  },
  {
    id: 'conv-002',
    title: 'FastAPI authentication architecture',
    preview: 'Explain cookie-based JWT authentication.',
    createdAt: '2026-11-04T09:00:00.000Z',
    updatedAt: '2026-11-04T15:20:00.000Z',
    messageCount: 18,
  },
  {
    id: 'conv-003',
    title: 'Analyze quarterly business report',
    preview: 'Summarize the revenue and performance trends.',
    createdAt: '2026-11-04T07:00:00.000Z',
    updatedAt: '2026-11-04T11:30:00.000Z',
    messageCount: 8,
  },
  {
    id: 'conv-004',
    title: 'Python asynchronous programming',
    preview: 'Explain async, await and event loops.',
    createdAt: '2026-11-02T06:00:00.000Z',
    updatedAt: '2026-11-03T12:15:00.000Z',
    messageCount: 14,
  },
  {
    id: 'conv-005',
    title: 'Database schema design',
    preview: 'Review the document and conversation tables.',
    createdAt: '2026-10-29T08:00:00.000Z',
    updatedAt: '2026-10-30T10:10:00.000Z',
    messageCount: 10,
  },
  {
    id: 'conv-006',
    title: 'AI agent tool calling',
    preview: 'Understand the agent execution loop.',
    createdAt: '2026-10-25T09:00:00.000Z',
    updatedAt: '2026-10-26T14:00:00.000Z',
    messageCount: 16,
  },
];
