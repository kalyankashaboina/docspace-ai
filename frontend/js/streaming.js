import {
    updateAssistantMessage as renderAssistantMessage,
} from "./messages.js";


// ============================================================
// STREAM MESSAGE
// ============================================================

export async function streamMessage(
    conversationId,
    content,
) {
    const response =
        await fetch(
            `http://localhost:8000/conversations/${conversationId}/messages/stream`,
            {
                method: "POST",

                credentials: "include",

                headers: {
                    "Content-Type": "application/json",
                    "Accept": "text/event-stream",
                },

                body: JSON.stringify({
                    content,
                }),
            },
        );

// debugger
    console.log(
        "========== STREAM RESPONSE ==========",
    );
console.log(
        "Response Object:",
        response,
    );
    console.log(
        "Status:",
        response.status,
    );

    console.log(
        "Status Text:",
        response.statusText,
    );

    console.log(
        "Headers:",
        Object.fromEntries(
            response.headers.entries(),
        ),
    );

    console.log(
        "Body:",
        response.body,
    );

    console.log(
        "======================================",
    );


    // ========================================================
    // HTTP ERROR
    // ========================================================

    if (!response.ok) {

        let message =
            "Message request failed.";


        try {

            const error =
                await response.json();

            message =
                error.message ||
                message;

        } catch {
            // Keep default message.
        }


        throw new Error(message);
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

        console.log(
            "STREAM EVENT:",
            event,
        );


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

                console.log(
                    "STREAM CITATION:",
                    event,
                );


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

                console.warn(
                    "Unknown stream event:",
                    event,
                );
        }
    }


    // ========================================================
    // PROCESS SSE BLOCK
    // ========================================================

    function processSSEBlock(
        block,
    ) {
        console.log(
            "========== RAW SSE BLOCK ==========",
        );

        console.log(
            block,
        );

        console.log(
            "====================================",
        );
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


            console.log(
                "========== STREAM CHUNK ==========",
            );

            console.log(
                "Done:",
                done,
            );

            console.log(
                "Raw Uint8Array:",
                value,
            );


            if (value) {
                const decodedChunk =
                    decoder.decode(
                        value,
                        {
                            stream: true,
                        },
                    );

                console.log(
                    "Decoded chunk:",
                    decodedChunk,
                );

                buffer += decodedChunk;
            }

            console.log(
                "==================================",
            );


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