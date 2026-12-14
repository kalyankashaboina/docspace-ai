import {
    getState,
    setConversations,
    setCurrentConversation,
    setMessages,
} from "./state.js";

import { api } from "./api.js";

import {
    renderMessages,
} from "./messages.js";


export async function loadConversations() {

    const response =
        await api.getConversations();

    const conversations =
        response.data || [];

    setConversations(
        conversations,
    );

    renderConversationList(
        conversations,
    );
}


export function renderConversationList(
    conversations,
) {
    const container =
        document.getElementById(
            "conversation-list",
        );

    container.innerHTML = "";

    for (const conversation of conversations) {

        const button =
            document.createElement("button");

        button.className =
            "conversation-item";

        button.dataset.id =
            conversation.id;

        button.textContent =
            conversation.title ||
            "New conversation";

        button.addEventListener(
            "click",
            () => openConversation(
                conversation.id,
            ),
        );

        container.appendChild(
            button,
        );
    }
}


export async function openConversation(
    conversationId,
) {
    const state = getState();

    setCurrentConversation(
        conversationId,
    );

    const response =
        await api.getMessages(
            conversationId,
        );

    const messages =
        response.data || [];

    setMessages(
        conversationId,
        messages,
    );

    const title =
        state.conversations.find(
            (item) =>
                item.id === conversationId,
        )?.title;

    document.getElementById(
        "conversation-title",
    ).textContent =
        title || "Conversation";

    renderMessages(
        document.getElementById(
            "messages-container",
        ),
        messages,
    );
}