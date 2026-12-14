const state = {
    currentUser: null,

    conversations: [],

    currentConversationId: null,

    messages: {},

    isStreaming: false,

    isLoading: false,
};

export function getState() {
    return state;
}

export function setCurrentUser(user) {
    state.currentUser = user;
}

export function setConversations(conversations) {
    state.conversations = conversations;
}

export function removeConversation(conversationId) {
    state.conversations = state.conversations.filter(
        (conversation) => conversation.id !== conversationId,
    );

    delete state.messages[conversationId];

    if (state.currentConversationId === conversationId) {
        state.currentConversationId = null;
    }
}

export function setCurrentConversation(id) {
    state.currentConversationId = id;
}

export function setMessages(conversationId, messages) {
    state.messages[conversationId] = messages;
}

export function addMessage(conversationId, message) {
    if (!state.messages[conversationId]) {
        state.messages[conversationId] = [];
    }

    state.messages[conversationId].push(message);
}

export function updateMessage(
    conversationId,
    messageId,
    updates,
) {
    const messages = state.messages[conversationId] || [];

    const message = messages.find(
        (item) => item.id === messageId,
    );

    if (message) {
        Object.assign(message, updates);
    }
}

export function setStreaming(value) {
    state.isStreaming = value;
}

export function setLoading(value) {
    state.isLoading = value;
}