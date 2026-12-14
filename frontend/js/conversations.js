import {
    getState,
    removeConversation as removeConversationFromState,
    setConversations,
    setCurrentConversation,
    setMessages,
} from "./state.js";

import { api } from "./api.js";

import { renderMessages } from "./messages.js";

let openRequestId = 0;
let listRequestId = 0;
let conversationListError = null;

export async function loadConversations() {
    const requestId = ++listRequestId;
    conversationListError = null;
    renderConversationList(getState().conversations, "Loading conversations...");

    try {
        const response = await api.getConversations();

        if (!Array.isArray(response?.data)) {
            throw new Error("The server returned an invalid conversation list.");
        }

        if (requestId !== listRequestId) {
            return [];
        }

        const currentConversationId = getState().currentConversationId;
        setConversations(response.data);
        setConversations(response.data);
        renderConversationList(response.data);

        if (
            currentConversationId &&
            !response.data.some(
                (conversation) => conversation.id === currentConversationId,
            )
        ) {
            setCurrentConversation(null);
            setMessages(currentConversationId, []);
            document.getElementById("conversation-title").textContent =
                "Conversation not found";
            renderConversationMessageState(
                "Conversation not found",
                "It may have been deleted or is no longer available.",
                "Start a new chat",
                startNewConversation,
            );
            renderConversationList(response.data);
        }

        return response.data;
    } catch (error) {
        console.error("Could not load conversations:", error);

        if (requestId === listRequestId) {
            conversationListError =
                error.message || "Could not load conversations.";
            renderConversationList(
                getState().conversations,
                conversationListError,
            );
        }

        return [];
    }
}

export function renderConversationList(
    conversations,
    statusMessage = conversationListError,
) {
    const container = document.getElementById("conversation-list");
    container.replaceChildren();

    if (statusMessage && conversations.length === 0) {
        renderListMessage(
            container,
            statusMessage,
            statusMessage !== "Loading conversations...",
        );
        return;
    }

    if (conversations.length === 0) {
        renderListMessage(container, "No conversations yet.");
        return;
    }

    for (const conversation of conversations) {
        const item = document.createElement("div");
        item.className = "conversation-item";
        const isActive =
            getState().currentConversationId === conversation.id;

        if (isActive) {
            item.classList.add("active");
        }

        const button = document.createElement("button");
        button.type = "button";
        button.className = "conversation-open-button";
        button.dataset.id = conversation.id;
        button.disabled = getState().isStreaming;

        if (isActive) {
            button.setAttribute("aria-current", "page");
        }

        button.textContent = conversation.title || "New conversation";
        button.addEventListener("click", () => {
            openConversation(conversation.id);
        });

        const menuContainer = document.createElement("div");
        menuContainer.className = "conversation-menu-container";

        const menuToggle = document.createElement("button");
        menuToggle.className = "conversation-menu-toggle";
        menuToggle.type = "button";
        menuToggle.textContent = "\u22ef";
        menuToggle.title = "Conversation options";
        menuToggle.setAttribute("aria-label", "Conversation options");
        menuToggle.setAttribute("aria-expanded", "false");
        menuToggle.disabled = getState().isStreaming;

        const menu = document.createElement("div");
        menu.className = "conversation-menu";
        menu.hidden = true;

        const deleteButton = document.createElement("button");
        deleteButton.className = "conversation-delete-button";
        deleteButton.type = "button";
        deleteButton.textContent = "Delete";
        deleteButton.addEventListener("click", async (event) => {
            event.stopPropagation();

            if (getState().isStreaming || !window.confirm("Delete this conversation?")) {
                return;
            }

            deleteButton.disabled = true;

            try {
                await api.deleteConversation(conversation.id);
                if (getState().currentConversationId === conversation.id) {
                    openRequestId += 1;
                }
                removeConversationFromState(conversation.id);
                renderConversationList(getState().conversations);

                if (getState().currentConversationId === null) {
                    document.getElementById("conversation-title").textContent =
                        "New chat";
                    renderMessages(
                        document.getElementById("messages-container"),
                        [],
                    );
                }
            } catch (error) {
                console.error("Could not delete conversation:", error);
                conversationListError =
                    error.message || "Could not delete this conversation.";
                renderConversationList(
                    getState().conversations,
                    conversationListError,
                );
            }
        });

        menuToggle.addEventListener("click", (event) => {
            event.stopPropagation();

            const willOpen = menu.hidden;
            container.querySelectorAll(".conversation-menu").forEach((otherMenu) => {
                otherMenu.hidden = true;
            });
            container.querySelectorAll(".conversation-menu-toggle").forEach(
                (otherToggle) => {
                    otherToggle.setAttribute("aria-expanded", "false");
                },
            );
            menu.hidden = !willOpen;
            menuToggle.setAttribute("aria-expanded", String(willOpen));
        });

        menu.appendChild(deleteButton);
        menuContainer.append(menuToggle, menu);
        item.append(button, menuContainer);
        container.appendChild(item);
    }

    if (statusMessage) {
        renderListMessage(
            container,
            statusMessage,
            statusMessage !== "Loading conversations...",
        );
    }
}

function renderListMessage(container, message, canRetry = false) {
    const stateMessage = document.createElement("div");
    stateMessage.className = "conversation-list-state";
    stateMessage.textContent = message;
    container.appendChild(stateMessage);

    if (canRetry) {
        const retryButton = document.createElement("button");
        retryButton.type = "button";
        retryButton.className = "conversation-retry-button";
        retryButton.textContent = "Retry";
        retryButton.addEventListener("click", loadConversations);
        container.appendChild(retryButton);
    }
}

function closeMobileSidebar() {
    document.getElementById("sidebar").classList.remove("open");

    const menuButton = document.getElementById("mobile-menu-button");
    menuButton.setAttribute("aria-expanded", "false");
    menuButton.setAttribute("aria-label", "Open conversations");
}

export function startNewConversation() {
    if (getState().isStreaming) {
        return;
    }

    openRequestId += 1;
    closeMobileSidebar();
    setCurrentConversation(null);
    renderConversationList(getState().conversations);
    document.getElementById("conversation-title").textContent = "New chat";
    renderMessages(
        document.getElementById("messages-container"),
        [],
    );
}

export async function openConversation(conversationId) {
    if (getState().isStreaming) {
        return;
    }

    const requestId = ++openRequestId;
    closeMobileSidebar();
    setCurrentConversation(conversationId);
    renderConversationList(getState().conversations);

    const title =
        getState().conversations.find((item) => item.id === conversationId)?.title ||
        "Conversation";

    document.getElementById("conversation-title").textContent = title;
    renderConversationMessageState("Loading conversation...");

    try {
        const response = await api.getMessages(conversationId);

        if (
            requestId !== openRequestId ||
            getState().currentConversationId !== conversationId
        ) {
            return;
        }

        if (!Array.isArray(response?.data)) {
            throw new Error("The server returned an invalid message list.");
        }

        setMessages(conversationId, response.data);
        renderMessages(
            document.getElementById("messages-container"),
            response.data,
        );
    } catch (error) {
        if (
            requestId !== openRequestId ||
            getState().currentConversationId !== conversationId
        ) {
            return;
        }

        console.error("Could not open conversation:", error);

        if (error.status === 404) {
            removeConversationFromState(conversationId);
            renderConversationList(getState().conversations);
            document.getElementById("conversation-title").textContent =
                "Conversation not found";
            setCurrentConversation(null);
            renderConversationMessageState(
                "Conversation not found",
                "It may have been deleted or is no longer available.",
                "Start a new chat",
                startNewConversation,
            );
            return;
        }

        renderConversationMessageState(
            "Could not open conversation",
            error.message || "Please check your connection and try again.",
            "Retry",
            () => openConversation(conversationId),
        );
    }
}

function renderConversationMessageState(
    heading,
    message = "",
    actionLabel = null,
    action = null,
) {
    const container = document.getElementById("messages-container");
    const state = document.createElement("div");
    state.className = "empty-state conversation-message-state";

    const title = document.createElement("h2");
    title.textContent = heading;
    state.appendChild(title);

    if (message) {
        const description = document.createElement("p");
        description.textContent = message;
        state.appendChild(description);
    }

    if (actionLabel && action) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "conversation-retry-button";
        button.textContent = actionLabel;
        button.addEventListener("click", action);
        state.appendChild(button);
    }

    container.replaceChildren(state);
}
