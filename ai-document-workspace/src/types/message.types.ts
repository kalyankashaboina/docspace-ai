export interface Citation {
  id: string;
  documentId: string;
  documentName: string;
  pageNumber?: number;
  excerpt: string;
}

export interface MessageAttachment {
  id: string;
  name: string;
  mimeType: string;
  size: number;
}

export interface ChatMessage {
  id: string;
  conversationId: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  createdAt: string;
  status: 'sending' | 'streaming' | 'completed' | 'error';
  citations?: Citation[];
  attachments?: MessageAttachment[];
}
