import { createSlice, type PayloadAction } from '@reduxjs/toolkit';

import type { Conversation } from '../../types/conversation.types';
import type { ChatMessage, MessageAttachment } from '../../types/message.types';

import { mockConversations, mockMessages } from '../../mocks';

interface ChatState {
  conversations: Conversation[];
  messagesByConversation: Record<string, ChatMessage[]>;
  activeConversationId: string | null;
  isNewConversation: boolean;
  isConversationSearchOpen: boolean;
}

interface EditUserMessagePayload {
  conversationId: string;
  messageId: string;
  content: string;
  attachments?: MessageAttachment[];
}

interface DeleteMessagePayload {
  conversationId: string;
  messageId: string;
}

const initialMessagesByConversation = mockMessages.reduce<
  Record<string, ChatMessage[]>
>((accumulator, message) => {
  if (!accumulator[message.conversationId]) {
    accumulator[message.conversationId] = [];
  }

  accumulator[message.conversationId].push(message);

  return accumulator;
}, {});

const initialState: ChatState = {
  conversations: mockConversations,
  messagesByConversation: initialMessagesByConversation,
  activeConversationId: null,
  isNewConversation: true,
  isConversationSearchOpen: false,
};

function updateConversationMetadata(state: ChatState, conversationId: string) {
  const conversation = state.conversations.find(
    (item) => item.id === conversationId,
  );

  if (!conversation) return;

  const messages = state.messagesByConversation[conversationId] ?? [];
  const lastMessage = messages[messages.length - 1];

  conversation.messageCount = messages.length;
  conversation.preview = lastMessage?.content || 'No messages yet';
  conversation.updatedAt = lastMessage?.createdAt ?? conversation.createdAt;

  state.conversations.sort(
    (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime(),
  );
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,

  reducers: {
    setActiveConversation: (state, action: PayloadAction<string>) => {
      state.activeConversationId = action.payload;
      state.isNewConversation = false;
    },

    startNewConversation: (state) => {
      state.activeConversationId = null;
      state.isNewConversation = true;
    },

    setConversationSearchOpen: (state, action: PayloadAction<boolean>) => {
      state.isConversationSearchOpen = action.payload;
    },

    createConversation: (state, action: PayloadAction<Conversation>) => {
      const existing = state.conversations.find(
        (conversation) => conversation.id === action.payload.id,
      );

      if (!existing) {
        state.conversations.unshift(action.payload);
      }

      state.activeConversationId = action.payload.id;
      state.isNewConversation = false;
    },

    addMessage: (state, action: PayloadAction<ChatMessage>) => {
      const message = action.payload;
      const conversationId = message.conversationId;

      if (!state.messagesByConversation[conversationId]) {
        state.messagesByConversation[conversationId] = [];
      }

      state.messagesByConversation[conversationId].push(message);

      updateConversationMetadata(state, conversationId);

      state.activeConversationId = conversationId;
      state.isNewConversation = false;
    },

    editUserMessage: (state, action: PayloadAction<EditUserMessagePayload>) => {
      const { conversationId, messageId, content, attachments } =
        action.payload;

      const messages = state.messagesByConversation[conversationId];

      if (!messages) return;

      const messageIndex = messages.findIndex(
        (message) => message.id === messageId,
      );

      if (messageIndex === -1) return;

      const message = messages[messageIndex];

      if (message.role !== 'user') return;

      message.content = content;
      message.createdAt = new Date().toISOString();
      message.status = 'completed';

      if (attachments !== undefined) {
        message.attachments = attachments;
      }

      // Later messages depend on the original user prompt.
      messages.splice(messageIndex + 1);

      updateConversationMetadata(state, conversationId);

      state.activeConversationId = conversationId;
      state.isNewConversation = false;
    },

    deleteMessage: (state, action: PayloadAction<DeleteMessagePayload>) => {
      const { conversationId, messageId } = action.payload;

      const messages = state.messagesByConversation[conversationId];

      if (!messages) return;

      const messageIndex = messages.findIndex(
        (message) => message.id === messageId,
      );

      if (messageIndex === -1) return;

      const message = messages[messageIndex];

      if (message.role === 'user') {
        // Remove this prompt and all responses generated after it.
        messages.splice(messageIndex);
      } else {
        messages.splice(messageIndex, 1);
      }

      updateConversationMetadata(state, conversationId);
    },

    deleteConversation: (state, action: PayloadAction<string>) => {
      const conversationId = action.payload;

      state.conversations = state.conversations.filter(
        (conversation) => conversation.id !== conversationId,
      );

      delete state.messagesByConversation[conversationId];

      if (state.activeConversationId === conversationId) {
        state.activeConversationId = null;
        state.isNewConversation = true;
      }
    },

    renameConversation: (
      state,
      action: PayloadAction<{
        conversationId: string;
        title: string;
      }>,
    ) => {
      const conversation = state.conversations.find(
        (item) => item.id === action.payload.conversationId,
      );

      if (conversation) {
        conversation.title = action.payload.title;
      }
    },
  },
});

export const {
  setActiveConversation,
  startNewConversation,
  setConversationSearchOpen,
  createConversation,
  addMessage,
  editUserMessage,
  deleteMessage,
  deleteConversation,
  renameConversation,
} = chatSlice.actions;

export default chatSlice.reducer;
