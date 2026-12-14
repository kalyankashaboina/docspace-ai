const API_BASE_URL = "http://localhost:8000";


// ============================================================
// GENERIC HTTP REQUEST
// ============================================================

async function request(
    path,
    options = {},
) {

    const response = await fetch(
        `${API_BASE_URL}${path}`,
        {
            credentials: "include",

            ...options,

            headers: {
                "Content-Type": "application/json",

                ...(options.headers || {}),
            },
        },
    );


    if (!response.ok) {

        let error;

        try {

            error = await response.json();

        } catch {

            error = {
                message: "Request failed",
            };
        }


        throw new Error(
            error.message ||
            error.detail ||
            "Request failed",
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


    /*
     * IMPORTANT:
     *
     * Do not set Content-Type manually here.
     *
     * The browser automatically creates:
     *
     * multipart/form-data;
     * boundary=...
     *
     * when FormData is used.
     */
    const response = await fetch(
        `${API_BASE_URL}/documents/`,
        {
            method: "POST",

            credentials: "include",

            body: formData,
        },
    );


    if (!response.ok) {

        let error;

        try {

            error = await response.json();

        } catch {

            error = {
                message:
                    "Document upload failed.",
            };
        }


        throw new Error(
            error.message ||
            error.detail ||
            "Document upload failed.",
        );
    }


    return response.json();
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
            `/conversations/${conversationId}`,
        );
    },

    getMessages(
        conversationId,
    ) {

        return request(
            `/conversations/${conversationId}/messages/`,
        );
    },

    deleteConversation(
        conversationId,
    ) {

        return request(
            `/conversations/${conversationId}`,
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
            `${API_BASE_URL}/conversations/${conversationId}/messages/stream`,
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
    ) {

        return uploadDocumentRequest(
            file,
            name,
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
            `/documents/${documentId}`,
        );
    },


    updateDocument(
        documentId,
        name,
    ) {

        return request(
            `/documents/${documentId}`,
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
            `${API_BASE_URL}/documents/${documentId}/file`,
            {
                method: "PUT",

                credentials: "include",

                body: formData,
            },
        )
            .then(
                async (response) => {

                    if (!response.ok) {

                        let error;

                        try {

                            error =
                                await response.json();

                        } catch {

                            error = {
                                message:
                                    "Document file update failed.",
                            };
                        }


                        throw new Error(
                            error.message ||
                            error.detail ||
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
            `/documents/${documentId}/archive`,
            {
                method: "POST",
            },
        );
    },


    deleteDocument(
        documentId,
    ) {

        return request(
            `/documents/${documentId}`,
            {
                method: "DELETE",
            },
        );
    },
};