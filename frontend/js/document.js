import { api } from "./api.js";


// ============================================================
// DOCUMENT UPLOAD STATE
// ============================================================

const uploadState = {

    isUploading: false,

    totalFiles: 0,

    completedFiles: 0,

    failedFiles: 0,

    errors: [],
};

let statusTimeoutId = null;


// ============================================================
// DOM ELEMENTS
// ============================================================

const elements = {

    attachButton:
        document.getElementById(
            "attach-button",
        ),

    fileInput:
        document.getElementById(
            "file-input",
        ),

    uploadStatus:
        document.getElementById(
            "document-upload-status",
        ),
};


// ============================================================
// INITIALIZE
// ============================================================

export function initializeDocumentUpload() {

    if (
        !elements.attachButton ||
        !elements.fileInput
    ) {

        console.error(
            "Document upload elements were not found.",
        );

        return;
    }


    registerEvents();
}


// ============================================================
// EVENTS
// ============================================================

function registerEvents() {

    elements.attachButton.addEventListener(
        "click",
        handleAttachClick,
    );


    elements.fileInput.addEventListener(
        "change",
        handleFileSelection,
    );
}


// ============================================================
// OPEN FILE PICKER
// ============================================================

function handleAttachClick() {

    if (
        uploadState.isUploading
    ) {

        return;
    }


    elements.fileInput.click();
}


// ============================================================
// FILE SELECTION
// ============================================================

async function handleFileSelection(
    event,
) {

    const files = Array.from(
        event.target.files || [],
    );


    if (!files.length) {

        return;
    }


    try {

        await uploadFiles(
            files,
        );

    } catch (error) {

        console.error(
            "Document upload failed:",
            error,
        );

        showUploadError(
            error,
        );

    } finally {

        /*
         * Reset the input.
         *
         * This is important because the user
         * should be able to select the same
         * file again after an upload/error.
         */
        elements.fileInput.value = "";
    }
}


// ============================================================
// UPLOAD MULTIPLE FILES
// ============================================================

async function uploadFiles(
    files,
) {

    if (
        uploadState.isUploading
    ) {

        return;
    }


    uploadState.isUploading = true;

    uploadState.totalFiles =
        files.length;

    uploadState.completedFiles = 0;

    uploadState.failedFiles = 0;

    uploadState.errors = [];


    setUploadLoading(true);


    try {

        /*
         * Upload sequentially.
         *
         * We intentionally do not use:
         *
         * Promise.all(files.map(...))
         *
         * because documents may be large.
         *
         * Sequential uploads:
         * - reduce concurrent memory usage
         * - avoid many large requests
         * - give us predictable UI state
         * - make future queueing easier
         */
        for (
            const file of files
        ) {

            try {

                validateFile(
                    file,
                );


                showUploadProgress(file.name);


                await uploadSingleFile(
                    file,
                    (progress) => {
                        showUploadProgress(file.name, progress);
                    },
                );


                uploadState.completedFiles += 1;

            } catch (error) {

                uploadState.failedFiles += 1;
                uploadState.errors.push(
                    `${file.name}: ${error.message || "Upload failed."}`,
                );


                console.error(
                    `Failed to upload "${file.name}":`,
                    error,
                );
            }
        }


        handleUploadComplete();

    } finally {

        uploadState.isUploading = false;

        setUploadLoading(false);
    }
}


// ============================================================
// SINGLE FILE UPLOAD
// ============================================================

async function uploadSingleFile(
    file,
    onProgress,
) {

    /*
     * This await is important.
     *
     * We do not mark the upload as complete
     * until FastAPI has responded successfully.
     *
     * Therefore:
     *
     * Browser
     *    ↓
     * FastAPI
     *    ↓
     * PostgreSQL
     *    ↓
     * FastAPI response
     *    ↓
     * await finishes
     *    ↓
     * UI says uploaded
     */
    const response =
        await api.uploadDocument(
            file,
            null,
            onProgress,
        );


    if (
        !response ||
        !response.data
    ) {

        throw new Error(
            "Document upload returned an invalid response.",
        );
    }


    return response.data;
}


// ============================================================
// VALIDATE FILE
// ============================================================

function validateFile(
    file,
) {

    if (!file) {

        throw new Error(
            "No file was selected.",
        );
    }


    if (file.size === 0) {

        throw new Error(
            `"${file.name}" is empty.`,
        );
    }
}


// ============================================================
// LOADING STATE
// ============================================================

function setUploadLoading(
    isLoading,
) {

    elements.attachButton.disabled =
        isLoading;


    if (isLoading) {

        elements.attachButton.classList.add(
            "document-upload-loading",
        );

    } else {

        elements.attachButton.classList.remove(
            "document-upload-loading",
        );
    }
}


// ============================================================
// UPLOAD PROGRESS MESSAGE
// ============================================================

function showUploadProgress(
    filename,
    progress = null,
) {

    const currentNumber =
        uploadState.completedFiles +
        uploadState.failedFiles +
        1;


    setUploadStatus(
        `Uploading ${currentNumber} of ${uploadState.totalFiles}: ${filename}`,
        "loading",
        progress,
    );
}


// ============================================================
// UPLOAD COMPLETE
// ============================================================

function handleUploadComplete() {

    const {
        totalFiles,
        completedFiles,
        failedFiles,
    } = uploadState;


    if (
        failedFiles === 0
    ) {

        setUploadStatus(
            `${completedFiles} document${
                completedFiles === 1
                    ? ""
                    : "s"
            } uploaded successfully.`,
            "success",
        );

    } else if (
        completedFiles > 0
    ) {

        setUploadStatus(
            `${completedFiles} of ${totalFiles} documents uploaded. ${uploadState.errors.join(" ")}`,
            "warning",
        );

    } else {

        setUploadStatus(
            uploadState.errors.join(" ") || "Document upload failed.",
            "error",
        );
    }


    hideStatusAfterDelay();
}


// ============================================================
// ERROR
// ============================================================

function showUploadError(
    error,
) {

    setUploadStatus(
        error?.message ||
        "Document upload failed.",
        "error",
    );


    hideStatusAfterDelay();
}


// ============================================================
// STATUS UI
// ============================================================

function setUploadStatus(
    message,
    type = "loading",
    progress = null,
) {

    const status =
        elements.uploadStatus;


    if (!status) {

        return;
    }


    if (statusTimeoutId !== null) {
        window.clearTimeout(statusTimeoutId);
        statusTimeoutId = null;
    }

    status.replaceChildren();

    if (type === "loading") {
        const indicator = document.createElement("span");
        indicator.className = "document-upload-progress";
        indicator.setAttribute("role", "progressbar");
        indicator.setAttribute("aria-label", "Upload progress");

        if (progress === null) {
            indicator.classList.add("indeterminate");
            indicator.setAttribute("aria-valuetext", "Upload in progress");
        } else {
            indicator.style.setProperty("--progress", `${progress}%`);
            indicator.setAttribute("aria-valuemin", "0");
            indicator.setAttribute("aria-valuemax", "100");
            indicator.setAttribute("aria-valuenow", String(progress));
        }

        const label = document.createElement("span");
        label.className = "document-upload-status-label";
        label.textContent = message;
        status.append(indicator, label);
    } else {
        status.textContent = message;
    }


    status.classList.remove(
        "hidden",
        "success",
        "warning",
        "error",
        "loading",
    );


    status.classList.add(
        type,
    );
}


// ============================================================
// HIDE STATUS
// ============================================================

function hideStatusAfterDelay() {

    statusTimeoutId = window.setTimeout(
        () => {

            if (
                !elements.uploadStatus
            ) {

                return;
            }


            elements.uploadStatus.classList.add(
                "hidden",
            );
            statusTimeoutId = null;
        },
        3000,
    );
}