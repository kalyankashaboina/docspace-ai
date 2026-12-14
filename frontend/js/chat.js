import {
    getState,
    addMessage,
    setStreaming,
    setCurrentConversation
} from "./state.js";

import {
    api,
} from "./api.js";

import {
    streamMessage,
} from "./streaming.js";

import {
    loadConversations,
} from "./conversations.js";

import {
    createMessageElement,
} from "./messages.js";


// ============================================================
// SEND MESSAGE
// ============================================================

export async function sendMessage(
    content,
) {

    const state =
        getState();


    // ========================================================
    // PREVENT DUPLICATE SEND
    // ========================================================

    if (state.isStreaming) {
        return;
    }


    content =
        content.trim();


    if (!content) {
        return;
    }

    setStreaming(true);

    try {

        // ====================================================
        // GET CURRENT CONVERSATION
        // ====================================================

        let conversationId =
            state.currentConversationId;


        // ====================================================
        // CREATE CONVERSATION FOR NEW CHAT
        // ====================================================

        if (!conversationId) {

            const response =
                await api.createConversation(
                    content.slice(0, 50),
                );


            conversationId =
                response.data.id;


            setCurrentConversation(
                conversationId,
            );
        }


        // ====================================================
        // GET MESSAGE CONTAINER
        // ====================================================

        const container =
            document.getElementById(
                "messages-container",
            );


        if (!container) {

            throw new Error(
                "messages-container element was not found.",
            );
        }


        // ====================================================
        // SHOW USER MESSAGE
        // ====================================================

        const userMessage = {

            id:
                crypto.randomUUID(),

            role:
                "user",

            content,
        };


        addMessage(
            conversationId,
            userMessage,
        );


        container.appendChild(
            createMessageElement(
                userMessage,
            ),
        );


        container.scrollTop =
            container.scrollHeight;


        // ====================================================
        // CLEAR INPUT
        // ====================================================

        const messageInput =
            document.getElementById(
                "message-input",
            );


        if (messageInput) {

            messageInput.value = "";
        }


        // ====================================================
        // START STREAM
        // ====================================================

        console.log(
            "Starting message stream...",
        );


        console.log(
            "Conversation ID:",
            conversationId,
        );


        console.log(
            "Message:",
            content,
        );


        await streamMessage(
            conversationId,
            content,
        );


        // ====================================================
        // REFRESH SIDEBAR
        // ====================================================

        await loadConversations();

    } catch (error) {

        console.error(
            "Send message failed:",
            error,
        );


        const container =
            document.getElementById(
                "messages-container",
            );


        if (container) {

            const errorMessage = {

                id:
                    crypto.randomUUID(),

                role:
                    "assistant",

                content:
                    `Error: ${
                        error?.message ||
                        "Could not send message."
                    }`,
            };


            container.appendChild(
                createMessageElement(
                    errorMessage,
                ),
            );


            container.scrollTop =
                container.scrollHeight;
        }

    } finally {

        setStreaming(false);
    }
}