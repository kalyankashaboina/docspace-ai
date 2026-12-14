export function renderMessages(
    container,
    messages,
) {
    container.innerHTML = "";

    if (!messages.length) {
        renderEmptyState(container);
        return;
    }

    for (const message of messages) {
        container.appendChild(
            createMessageElement(message),
        );
    }

    scrollToBottom(container);
}


export function createMessageElement(message) {
    const wrapper = document.createElement("div");

    wrapper.className = `message-row ${message.role}`;

    const bubble = document.createElement("div");

    bubble.className = "message-bubble";

    if (message.role === "assistant") {
        bubble.innerHTML = formatAssistantMessage(
            message.content,
        );
    } else {
        bubble.textContent = message.content;
    }

    wrapper.appendChild(bubble);

    return wrapper;
}


export function appendAssistantMessage(
    container,
    message,
) {
    const element = createMessageElement(message);

    element.dataset.messageId = message.id;

    container.appendChild(element);

    scrollToBottom(container);

    return element;
}


export function updateAssistantMessage(
    element,
    content,
) {
    const bubble =
        element.querySelector(".message-bubble");

    bubble.innerHTML =
        formatAssistantMessage(content);
}


function formatAssistantMessage(content) {
    // Temporary safe rendering.
    // Markdown renderer can be introduced later.
    return escapeHtml(content)
        .replace(/\n/g, "<br>");
}


function escapeHtml(value) {
    const div = document.createElement("div");

    div.textContent = value;

    return div.innerHTML;
}


function renderEmptyState(container) {
    container.innerHTML = `
        <div class="empty-state">
            <div class="empty-state-icon">✦</div>
            <h2>How can I help you?</h2>
            <p>
                Ask anything or start a new conversation.
            </p>
        </div>
    `;
}


function scrollToBottom(container) {
    container.scrollTop =
        container.scrollHeight;
}