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

    renderMarkdown(
        bubble,
        message.content,
    );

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

    if (!bubble) {
        throw new Error(
            "Assistant message bubble was not found.",
        );
    }

    renderMarkdown(
        bubble,
        content,
    );
}


function renderMarkdown(container, source) {
    container.replaceChildren();

    const lines =
        String(source ?? "")
            .replace(/\r\n?/g, "\n")
            .split("\n");

    renderBlocks(container, lines);
}


function renderBlocks(container, lines) {
    let index = 0;

    while (index < lines.length) {
        const line = lines[index];

        if (!line.trim()) {
            index += 1;
            continue;
        }

        const fence =
            line.match(/^\s*(`{3,}|~{3,})\s*([^\s`]*)?.*$/);

        if (fence) {
            const codeLines = [];
            const fenceCharacter = fence[1][0];
            const fenceLength = fence[1].length;
            const language = fence[2] || "";
            index += 1;

            while (index < lines.length) {
                const closingFence =
                    lines[index].match(/^\s*(`{3,}|~{3,})\s*$/);

                if (
                    closingFence &&
                    closingFence[1][0] === fenceCharacter &&
                    closingFence[1].length >= fenceLength
                ) {
                    index += 1;
                    break;
                }

                codeLines.push(lines[index]);
                index += 1;
            }

            const pre = document.createElement("pre");
            const code = document.createElement("code");
            const safeLanguage =
                language.match(/^[\w+-]+$/)?.[0];

            if (safeLanguage) {
                code.dataset.language = safeLanguage;
            }

            code.textContent = codeLines.join("\n");
            pre.appendChild(code);
            container.appendChild(pre);
            continue;
        }

        const heading =
            line.match(/^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$/);

        if (heading) {
            const element =
                document.createElement(`h${heading[1].length}`);

            renderInline(element, heading[2]);
            container.appendChild(element);
            index += 1;
            continue;
        }

        if (/^\s{0,3}(?:[-*_]\s*){3,}$/.test(line)) {
            container.appendChild(
                document.createElement("hr"),
            );
            index += 1;
            continue;
        }

        if (/^\s{0,3}>/.test(line)) {
            const quoteLines = [];

            while (
                index < lines.length &&
                /^\s{0,3}>/.test(lines[index])
            ) {
                quoteLines.push(
                    lines[index].replace(/^\s{0,3}> ?/, ""),
                );
                index += 1;
            }

            const quote = document.createElement("blockquote");
            renderBlocks(quote, quoteLines);
            container.appendChild(quote);
            continue;
        }

        if (
            index + 1 < lines.length &&
            line.includes("|") &&
            isTableDivider(lines[index + 1])
        ) {
            const table = document.createElement("table");
            const header = document.createElement("thead");
            const headerRow = document.createElement("tr");

            for (const cellText of splitTableRow(line)) {
                const cell = document.createElement("th");
                renderInline(cell, cellText);
                headerRow.appendChild(cell);
            }

            header.appendChild(headerRow);
            table.appendChild(header);

            const body = document.createElement("tbody");
            index += 2;

            while (
                index < lines.length &&
                lines[index].includes("|") &&
                lines[index].trim()
            ) {
                const row = document.createElement("tr");

                for (const cellText of splitTableRow(lines[index])) {
                    const cell = document.createElement("td");
                    renderInline(cell, cellText);
                    row.appendChild(cell);
                }

                body.appendChild(row);
                index += 1;
            }

            table.appendChild(body);
            container.appendChild(table);
            continue;
        }

        if (matchListItem(line)) {
            const result = renderList(lines, index);
            container.appendChild(result.list);
            index = result.nextIndex;
            continue;
        }

        const paragraphLines = [line];
        index += 1;

        while (
            index < lines.length &&
            lines[index].trim() &&
            !startsBlock(lines, index)
        ) {
            paragraphLines.push(lines[index]);
            index += 1;
        }

        const paragraph = document.createElement("p");

        paragraphLines.forEach((paragraphLine, lineIndex) => {
            const hardBreak = /(?: {2,}|\\)$/.test(paragraphLine);
            const text =
                paragraphLine.replace(/(?: {2,}|\\)$/, "");

            renderInline(paragraph, text);

            if (
                lineIndex < paragraphLines.length - 1 &&
                hardBreak
            ) {
                paragraph.appendChild(
                    document.createElement("br"),
                );
            } else if (lineIndex < paragraphLines.length - 1) {
                paragraph.append(" ");
            }
        });

        container.appendChild(paragraph);
    }
}


function renderList(lines, startIndex) {
    const firstItem = matchListItem(lines[startIndex]);
    const baseIndent = firstItem.indent;
    const ordered = /^\d/.test(firstItem.marker);
    const list = document.createElement(
        ordered ? "ol" : "ul",
    );
    let lastItem = null;
    let index = startIndex;

    while (index < lines.length) {
        const current = matchListItem(lines[index]);

        if (!current || current.indent < baseIndent) {
            break;
        }

        if (current.indent > baseIndent) {
            if (!lastItem) {
                break;
            }

            const nested = renderList(lines, index);
            lastItem.appendChild(nested.list);
            index = nested.nextIndex;
            continue;
        }

        if (/^\d/.test(current.marker) !== ordered) {
            break;
        }

        lastItem = document.createElement("li");
        const task =
            current.content.match(/^\[([ xX])\]\s+(.+)$/);

        if (task) {
            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.checked = task[1].toLowerCase() === "x";
            checkbox.disabled = true;
            lastItem.appendChild(checkbox);
            lastItem.append(" ");
            renderInline(lastItem, task[2]);
        } else {
            renderInline(lastItem, current.content);
        }

        list.appendChild(lastItem);
        index += 1;
    }

    return {
        list,
        nextIndex: index,
    };
}


function matchListItem(line) {
    const match =
        line.match(/^(\s*)([-+*]|\d+[.)])\s+(.+)$/);

    if (!match) {
        return null;
    }

    return {
        indent: match[1].replace(/\t/g, "    ").length,
        marker: match[2],
        content: match[3],
    };
}


function startsBlock(lines, index) {
    const line = lines[index];

    return (
        /^\s*(`{3,}|~{3,})/.test(line) ||
        /^\s{0,3}#{1,6}\s/.test(line) ||
        /^\s{0,3}>/.test(line) ||
        /^\s{0,3}(?:[-*_]\s*){3,}$/.test(line) ||
        /^\s{0,3}([-+*]|\d+[.)])\s+/.test(line) ||
        (
            index + 1 < lines.length &&
            line.includes("|") &&
            isTableDivider(lines[index + 1])
        )
    );
}


function isTableDivider(line) {
    return /^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(
        line,
    );
}


function splitTableRow(line) {
    return line
        .trim()
        .replace(/^\|/, "")
        .replace(/\|$/, "")
        .split("|")
        .map((cell) => cell.trim());
}


function renderInline(container, source, autoLinkUrls = true) {
    const appendText = autoLinkUrls
        ? appendTextWithLinks
        : (element, text) => element.append(
            document.createTextNode(text),
        );
    const pattern =
        /`([^`\n]+)`|\[([^\]]+)\]\(([^)\s]+)(?:\s+["']([^"']*)["'])?\)|\*\*(.+?)\*\*|__(.+?)__|~~(.+?)~~|\*(?!\s)(.+?)(?<!\s)\*|(?<![\w])_(?!\s)(.+?)(?<!\s)_(?![\w])/g;

    let lastIndex = 0;
    let match;

    while ((match = pattern.exec(source)) !== null) {
        appendText(
            container,
            source.slice(lastIndex, match.index),
        );

        if (match[1] !== undefined) {
            const code = document.createElement("code");
            code.textContent = match[1];
            container.appendChild(code);
        } else if (match[2] !== undefined) {
            const url = safeLink(match[3]);

            if (!url) {
                container.append(
                    document.createTextNode(match[0]),
                );
            } else {
                const link = document.createElement("a");
                link.href = url.href;
                link.rel = "noopener noreferrer";

                if (
                    (url.protocol === "http:" ||
                        url.protocol === "https:") &&
                    url.origin !== window.location.origin
                ) {
                    link.target = "_blank";
                }

                renderInline(link, match[2], false);
                container.appendChild(link);
            }
        } else if (
            match[5] !== undefined ||
            match[6] !== undefined
        ) {
            const strong = document.createElement("strong");
            renderInline(strong, match[5] ?? match[6]);
            container.appendChild(strong);
        } else if (match[7] !== undefined) {
            const deleted = document.createElement("del");
            renderInline(deleted, match[7]);
            container.appendChild(deleted);
        } else if (match[8] !== undefined) {
            const emphasis = document.createElement("em");
            renderInline(emphasis, match[8]);
            container.appendChild(emphasis);
        } else {
            const emphasis = document.createElement("em");
            renderInline(emphasis, match[9]);
            container.appendChild(emphasis);
        }

        lastIndex = pattern.lastIndex;
    }

    appendText(
        container,
        source.slice(lastIndex),
    );
}


function appendTextWithLinks(container, source) {
    const pattern = /\b(?:https?:\/\/|www\.)[^\s<>"']+/gi;
    let lastIndex = 0;
    let match;

    while ((match = pattern.exec(source)) !== null) {
        let href = match[0].replace(/[.,!?;:]+$/, "");

        while (
            /[)\]}]$/.test(href) &&
            hasUnmatchedClosingDelimiter(href)
        ) {
            href = href.slice(0, -1);
        }

        const url = safeLink(href);

        if (!url) {
            continue;
        }

        container.append(
            document.createTextNode(
                source.slice(lastIndex, match.index),
            ),
        );

        appendLink(container, url, href);
        lastIndex = match.index + href.length;
    }

    container.append(
        document.createTextNode(source.slice(lastIndex)),
    );
}


function hasUnmatchedClosingDelimiter(value) {
    const delimiter = value[value.length - 1];
    const openingDelimiter = {
        ")": "(",
        "]": "[",
        "}": "{",
    }[delimiter];

    let depth = 0;

    for (const character of value) {
        if (character === openingDelimiter) {
            depth += 1;
        } else if (character === delimiter) {
            depth -= 1;
        }
    }

    return depth < 0;
}


function appendLink(container, url, label) {
    const link = document.createElement("a");

    link.href = url.href;
    link.rel = "noopener noreferrer";
    link.textContent = label;

    if (
        (url.protocol === "http:" ||
            url.protocol === "https:") &&
        url.origin !== window.location.origin
    ) {
        link.target = "_blank";
    }

    container.appendChild(link);
}


function safeLink(href) {
    try {
        const normalizedHref =
            /^www\./i.test(href)
                ? `https://${href}`
                : href;
        const url = new URL(
            normalizedHref,
            document.baseURI,
        );

        if (
            url.protocol === "http:" ||
            url.protocol === "https:" ||
            url.protocol === "mailto:"
        ) {
            return url;
        }
    } catch {
        return null;
    }

    return null;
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