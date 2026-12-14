import { api } from "./api.js";


// ============================================================
// DOCUMENT UPLOAD STATE
// ============================================================

const uploadState = {

    isUploading: false,

    totalFiles: 0,

    completedFiles: 0,

    failedFiles: 0,
};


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


                showUploadProgress(
                    file.name,
                );


                await uploadSingleFile(
                    file,
                );


                uploadState.completedFiles += 1;

            } catch (error) {

                uploadState.failedFiles += 1;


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

        showSpinner();

    } else {

        elements.attachButton.classList.remove(
            "document-upload-loading",
        );

        hideSpinner();
    }
}


// ============================================================
// SPINNER
// ============================================================

function showSpinner() {

    if (
        elements.attachButton.querySelector(
            ".document-upload-spinner",
        )
    ) {

        return;
    }


    const spinner =
        document.createElement(
            "span",
        );


    spinner.className =
        "document-upload-spinner";


    spinner.setAttribute(
        "aria-hidden",
        "true",
    );


    elements.attachButton.prepend(
        spinner,
    );
}


function hideSpinner() {

    const spinner =
        elements.attachButton.querySelector(
            ".document-upload-spinner",
        );


    if (spinner) {

        spinner.remove();
    }
}


// ============================================================
// UPLOAD PROGRESS MESSAGE
// ============================================================

function showUploadProgress(
    filename,
) {

    const currentNumber =
        uploadState.completedFiles +
        uploadState.failedFiles +
        1;


    setUploadStatus(
        `Uploading ${currentNumber} of ${uploadState.totalFiles}: ${filename}`,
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
            `${completedFiles} of ${totalFiles} documents uploaded. ${failedFiles} failed.`,
            "warning",
        );

    } else {

        setUploadStatus(
            "Document upload failed.",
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
) {

    const status =
        elements.uploadStatus;


    if (!status) {

        return;
    }


    status.textContent =
        message;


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

    window.setTimeout(
        () => {

            if (
                !elements.uploadStatus
            ) {

                return;
            }


            elements.uploadStatus.classList.add(
                "hidden",
            );
        },
        3000,
    );
}