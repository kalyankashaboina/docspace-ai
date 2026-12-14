export const API_BASE_URL = "http://localhost:8000";

function getErrorMessage(error, fallback) {
    if (typeof error?.message === "string" && error.message) {
        return error.message;
    }

    if (typeof error?.detail === "string" && error.detail) {
        return error.detail;
    }

    if (Array.isArray(error?.detail)) {
        return error.detail
            .map((item) => item.msg)
            .filter(Boolean)
            .join("; ") || fallback;
    }

    return fallback;
}

async function responseError(response, fallback) {
    let payload;

    try {
        payload = await response.json();
    } catch {
        payload = null;
    }

    const error = new Error(
        getErrorMessage(payload, fallback),
    );
    error.status = response.status;
    return error;
}


// ============================================================
// GENERIC HTTP REQUEST
// ============================================================

async function request(
    path,
    options = {},
) {
    const headers = {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(options.headers || {}),
    };

    const response = await fetch(
        `${API_BASE_URL}${path}`,
        {
            credentials: "include",

            ...options,

            headers,
        },
    );


    if (!response.ok) {
        throw await responseError(
            response,
            "Request failed.",
        );
    }


    return response.json();
}


// ============================================================
// DOCUMENT UPLOAD REQUEST
// ============================================================

async function uploadDocumentRequest(
    file,
    name = null,
    onProgress = () => {},
) {
    const formData =
        new FormData();

    formData.append(
        "file",
        file,
    );

    if (name) {
        formData.append(
            "name",
            name,
        );
    }

    return new Promise((resolve, reject) => {
        const request = new XMLHttpRequest();
        request.open("POST", `${API_BASE_URL}/documents/`);
        request.withCredentials = true;

        request.upload.addEventListener("progress", (event) => {
            if (event.lengthComputable) {
                onProgress(Math.round((event.loaded / event.total) * 100));
            }
        });

        request.addEventListener("load", () => {
            let payload;

            try {
                payload = JSON.parse(request.responseText);
            } catch {
                reject(new Error("The server returned an invalid upload response."));
                return;
            }

            if (request.status < 200 || request.status >= 300) {
                const error = new Error(
                    getErrorMessage(payload, "Document upload failed."),
                );
                error.status = request.status;
                reject(error);
                return;
            }

            resolve(payload);
        });

        request.addEventListener("error", () => {
            reject(new Error("Document upload failed due to a network error."));
        });

        request.addEventListener("abort", () => {
            reject(new Error("Document upload was cancelled."));
        });

        request.send(formData);
    });
}


// ============================================================
// API
// ============================================================

export const api = {

    // ========================================================
    // AUTH
    // ========================================================

    getCurrentUser() {

        return request(
            "/auth/me",
        );
    },


    logout() {

        return request(
            "/auth/logout",
            {
                method: "POST",
            },
        );
    },


    // ========================================================
    // CONVERSATIONS
    // ========================================================

    getConversations() {

        return request(
            "/conversations/",
        );
    },


    createConversation(
        title = null,
    ) {

        return request(
            "/conversations/",
            {
                method: "POST",

                body: JSON.stringify({
                    title,
                }),
            },
        );
    },


    getConversation(
        conversationId,
    ) {

        return request(
            `/conversations/${encodeURIComponent(conversationId)}`,
        );
    },

    getMessages(
        conversationId,
    ) {

        return request(
            `/conversations/${encodeURIComponent(conversationId)}/messages/`,
        );
    },

    deleteConversation(
        conversationId,
    ) {

        return request(
            `/conversations/${encodeURIComponent(conversationId)}`,
            {
                method: "DELETE",
            },
        );
    },


    // ========================================================
    // MESSAGE STREAM
    // ========================================================

    streamMessage(
        conversationId,
        content,
    ) {

        return fetch(
            `${API_BASE_URL}/conversations/${encodeURIComponent(conversationId)}/messages/stream`,
            {
                method: "POST",

                credentials: "include",

                headers: {
                    "Content-Type":
                        "application/json",

                    "Accept":
                        "text/event-stream",
                },

                body: JSON.stringify({
                    content,
                }),
            },
        );
    },


    // ========================================================
    // DOCUMENTS
    // ========================================================

    uploadDocument(
        file,
        name = null,
        onProgress,
    ) {

        return uploadDocumentRequest(
            file,
            name,
            onProgress,
        );
    },


    getDocuments() {

        return request(
            "/documents/",
        );
    },


    getDocument(
        documentId,
    ) {

        return request(
            `/documents/${encodeURIComponent(documentId)}`,
        );
    },


    updateDocument(
        documentId,
        name,
    ) {

        return request(
            `/documents/${encodeURIComponent(documentId)}`,
            {
                method: "PATCH",

                body: JSON.stringify({
                    name,
                }),
            },
        );
    },


    updateDocumentFile(
        documentId,
        file,
    ) {

        const formData =
            new FormData();


        formData.append(
            "file",
            file,
        );


        return fetch(
            `${API_BASE_URL}/documents/${encodeURIComponent(documentId)}/file`,
            {
                method: "PUT",

                credentials: "include",

                body: formData,
            },
        )
            .then(
                async (response) => {

                    if (!response.ok) {
                        throw await responseError(
                            response,
                            "Document file update failed.",
                        );
                    }


                    return response.json();
                },
            );
    },


    archiveDocument(
        documentId,
    ) {

        return request(
            `/documents/${encodeURIComponent(documentId)}/archive`,
            {
                method: "POST",
            },
        );
    },


    deleteDocument(
        documentId,
    ) {

        return request(
            `/documents/${encodeURIComponent(documentId)}`,
            {
                method: "DELETE",
            },
        );
    },
};