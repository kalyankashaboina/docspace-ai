import {
    getState,
    removeConversation as removeConversationFromState,
    setConversations,
    setCurrentConversation,
    setMessages,
} from "./state.js";

import { api } from "./api.js";

import {
    renderMessages,
} from "./messages.js";

let openRequestId = 0;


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
        const item = document.createElement("div");
        item.className = "conversation-item";
        const isActive =
            getState().currentConversationId === conversation.id;

        if (isActive) {
            item.classList.add("active");
        }

        const button =
            document.createElement("button");

        button.type = "button";
        button.className = "conversation-open-button";

        button.dataset.id =
            conversation.id;

        if (isActive) {
            button.setAttribute("aria-current", "page");
        }

        button.textContent =
            conversation.title ||
            "New conversation";

        button.addEventListener(
            "click",
            () => {
                openConversation(conversation.id).catch((error) => {
                    console.error("Could not open conversation:", error);
                    window.alert(
                        error.message || "Could not open this conversation.",
                    );
                });
            },
        );

        const menuContainer = document.createElement("div");
        menuContainer.className = "conversation-menu-container";

        const menuToggle = document.createElement("button");
        menuToggle.className = "conversation-menu-toggle";
        menuToggle.type = "button";
        menuToggle.textContent = "\u22ef";
        menuToggle.title = "Conversation options";
        menuToggle.setAttribute("aria-label", "Conversation options");
        menuToggle.setAttribute("aria-expanded", "false");

        const menu = document.createElement("div");
        menu.className = "conversation-menu";
        menu.hidden = true;

        const deleteButton = document.createElement("button");
        deleteButton.className = "conversation-delete-button";
        deleteButton.type = "button";
        deleteButton.textContent = "Delete";
        deleteButton.addEventListener("click", async (event) => {
            event.stopPropagation();

            if (!window.confirm("Delete this conversation?")) {
                return;
            }

            deleteButton.disabled = true;

            try {
                await api.deleteConversation(conversation.id);
                openRequestId += 1;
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
                window.alert(
                    error.message || "Could not delete this conversation.",
                );
                deleteButton.disabled = false;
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
}


export function startNewConversation() {
    openRequestId += 1;
    setCurrentConversation(null);
    renderConversationList(getState().conversations);
    document.getElementById("conversation-title").textContent = "New chat";
    renderMessages(
        document.getElementById("messages-container"),
        [],
    );
}


export async function openConversation(
    conversationId,
) {
    const state = getState();
    const requestId = ++openRequestId;

    const response =
        await api.getMessages(
            conversationId,
        );

    if (requestId !== openRequestId) {
        return;
    }

    const messages =
        response.data || [];

    setCurrentConversation(conversationId);
    renderConversationList(state.conversations);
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