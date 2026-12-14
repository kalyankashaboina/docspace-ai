import {
    updateAssistantMessage as renderAssistantMessage,
} from "./messages.js";

import { api } from "./api.js";


// ============================================================
// STREAM MESSAGE
// ============================================================

export async function streamMessage(
    conversationId,
    content,
) {
    const response = await api.streamMessage(
        conversationId,
        content,
    );

    // ========================================================
    // HTTP ERROR
    // ========================================================

    if (!response.ok) {

        let payload;

        try {
            payload = await response.json();
        } catch {
            payload = null;
        }

        const message =
            payload?.message ||
            payload?.detail ||
            "Message request failed.";

        const error = new Error(
            typeof message === "string"
                ? message
                : "Message request failed.",
        );
        error.status = response.status;
        throw error;
    }


    // ========================================================
    // STREAM BODY
    // ========================================================

    if (!response.body) {

        throw new Error(
            "Streaming response body is unavailable.",
        );
    }


    const reader =
        response.body.getReader();


    const decoder =
        new TextDecoder("utf-8");


    let buffer = "";

    let assistantContent = "";

    let assistantElement = null;

    let streamStarted = false;

    let streamCompleted = false;

    let streamFailed = false;


    // ========================================================
    // CREATE ASSISTANT MESSAGE
    // ========================================================

    function createAssistantMessage() {

        const container =
            document.getElementById(
                "messages-container",
            );


        if (!container) {

            throw new Error(
                "messages-container element was not found.",
            );
        }

        container.querySelector(".empty-state")?.remove();

        const wrapper =
            document.createElement(
                "div",
            );


        wrapper.className =
            "message-row assistant";


        const bubble =
            document.createElement(
                "div",
            );


        bubble.className =
            "message-bubble";


        wrapper.appendChild(
            bubble,
        );


        container.appendChild(
            wrapper,
        );


        container.scrollTop =
            container.scrollHeight;


        return wrapper;
    }


    // ========================================================
    // UPDATE ASSISTANT MESSAGE
    // ========================================================

    function updateAssistantMessage() {

        if (!assistantElement) {

            assistantElement =
                createAssistantMessage();
        }


        renderAssistantMessage(
            assistantElement,
            assistantContent,
        );


        const container =
            document.getElementById(
                "messages-container",
            );


        if (container) {

            container.scrollTop =
                container.scrollHeight;
        }
    }


    // ========================================================
    // HANDLE STREAM EVENT
    // ========================================================

    function handleEvent(event) {

        switch (event.type) {

            // ------------------------------------------------
            // START
            // ------------------------------------------------

            case "start":

                streamStarted = true;


                if (!assistantElement) {

                    assistantElement =
                        createAssistantMessage();
                }


                break;


            // ------------------------------------------------
            // TOKEN
            // ------------------------------------------------

            case "token":

                assistantContent +=
                    String(
                        event.content ?? "",
                    );


                updateAssistantMessage();


                break;


            // ------------------------------------------------
            // CITATION
            // ------------------------------------------------

            case "citation":

                break;


            // ------------------------------------------------
            // ERROR
            // ------------------------------------------------

            case "error": {

                const message =
                    event?.error?.message ||
                    "The response could not be completed.";


                assistantContent =
                    assistantContent
                        ? `${assistantContent}\n\n${message}`
                        : message;


                updateAssistantMessage();

                streamFailed = true;

                break;
            }


            // ------------------------------------------------
            // DONE
            // ------------------------------------------------

            case "done":

                streamCompleted = true;


                updateAssistantMessage();


                break;


            // ------------------------------------------------
            // UNKNOWN
            // ------------------------------------------------

            default:

                console.warn("Unknown stream event:", event);
        }
    }


    // ========================================================
    // PROCESS SSE BLOCK
    // ========================================================

    function processSSEBlock(
        block,
    ) {
        const lines =
            block.split("\n");


        for (const line of lines) {

            if (!line.startsWith("data:")) {
                continue;
            }


            const data =
                line
                    .slice(5)
                    .trim();


            if (!data) {
                continue;
            }


            try {

                const event =
                    JSON.parse(data);


                handleEvent(event);

            } catch (error) {

                console.error(
                    "Invalid SSE event:",
                    data,
                    error,
                );
            }
        }
    }


    // ========================================================
    // READ STREAM
    // ========================================================

    try {

        while (true) {
            const {
                value,
                done,
            } = await reader.read();


            if (value) {
                const decodedChunk =
                    decoder.decode(
                        value,
                        {
                            stream: true,
                        },
                    );

                buffer += decodedChunk;
            }


            if (done) {
                break;
            }


            /*
             * SSE events are separated by:
             *
             * \n\n
             */

            const events =
                buffer.split(
                    "\n\n",
                );


            /*
             * The last item may be incomplete.
             */

            buffer =
                events.pop() || "";


            for (const event of events) {

                if (!event.trim()) {
                    continue;
                }


                processSSEBlock(
                    event,
                );
            }
        }


        // ====================================================
        // FLUSH DECODER
        // ====================================================

        buffer +=
            decoder.decode();


        if (buffer.trim()) {

            processSSEBlock(
                buffer,
            );
        }

    } finally {

        reader.releaseLock();
    }


    // ========================================================
    // VALIDATE STREAM
    // ========================================================

    if (!streamStarted) {

        throw new Error(
            "Server did not send a start event.",
        );
    }


    if (!streamCompleted && !streamFailed) {

        throw new Error(
            "Server closed the stream before completion.",
        );
    }


    return assistantContent;
}