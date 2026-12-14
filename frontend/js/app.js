import {
    initializeAuth,
    redirectToGoogleLogin,
    logout,
} from "./auth.js";


import {
    loadConversations,
    startNewConversation,
} from "./conversations.js";


import {
    sendMessage,
} from "./chat.js";


import {
    initializeDocumentUpload,
} from "./document.js";


// ============================================================
// APPLICATION ELEMENTS
// ============================================================

const elements = {

    loginPage:
        document.getElementById(
            "login-page",
        ),


    app:
        document.getElementById(
            "app",
        ),


    googleLoginButton:
        document.getElementById(
            "google-login-button",
        ),


    messageForm:
        document.getElementById(
            "message-form",
        ),


    messageInput:
        document.getElementById(
            "message-input",
        ),


    sendButton:
        document.getElementById(
            "send-button",
        ),


    messagesContainer:
        document.getElementById(
            "messages-container",
        ),


    logoutButton:
        document.getElementById(
            "logout-button",
        ),

    mobileMenuButton:
        document.getElementById(
            "mobile-menu-button",
        ),


    userName:
        document.getElementById(
            "user-name",
        ),


    userEmail:
        document.getElementById(
            "user-email",
        ),


    userAvatar:
        document.getElementById(
            "user-avatar",
        ),
};


// ============================================================
// INITIALIZE APPLICATION
// ============================================================

async function initialize() {

    try {

        const user =
            await initializeAuth();


        if (!user) {

            showLoginPage();

            registerLoginEvents();

            return;
        }


        showAuthenticatedApplication(
            user,
        );


        await loadConversations();


        registerApplicationEvents();


        /*
         * Document upload has its own module.
         *
         * app.js only initializes it.
         */
        initializeDocumentUpload();

    } catch (error) {

        console.error(
            "Application initialization failed:",
            error,
        );
    }
}


// ============================================================
// LOGIN PAGE
// ============================================================

function showLoginPage() {

    elements.loginPage.style.display =
        "flex";


    elements.app.classList.add(
        "app-hidden",
    );
}


function registerLoginEvents() {

    elements.googleLoginButton.addEventListener(
        "click",
        () => {

            redirectToGoogleLogin();

        },
    );
}


// ============================================================
// AUTHENTICATED APPLICATION
// ============================================================

function showAuthenticatedApplication(
    user,
) {

    elements.loginPage.style.display =
        "none";


    elements.app.classList.remove(
        "app-hidden",
    );


    elements.userName.textContent =
        user.name || "User";


    elements.userEmail.textContent =
        user.email || "";


    const name =
        user.name || "User";


    elements.userAvatar.textContent =
        name
            .charAt(0)
            .toUpperCase();
}


// ============================================================
// APPLICATION EVENTS
// ============================================================

function registerApplicationEvents() {

    // ========================================================
    // SEND MESSAGE
    // ========================================================

    elements.messageForm.addEventListener(
        "submit",
        async (event) => {

            event.preventDefault();


            const content =
                elements.messageInput.value;


            await sendMessage(
                content,
            );
        },
    );


    // ========================================================
    // LOGOUT
    // ========================================================

    elements.logoutButton.addEventListener(
        "click",
        logout,
    );

    document.getElementById("new-chat-button").addEventListener(
        "click",
        startNewConversation,
    );

    elements.mobileMenuButton.addEventListener("click", () => {
        const sidebar = document.getElementById("sidebar");
        const isOpen = sidebar.classList.toggle("open");

        elements.mobileMenuButton.setAttribute(
            "aria-expanded",
            String(isOpen),
        );
        elements.mobileMenuButton.setAttribute(
            "aria-label",
            isOpen ? "Close conversations" : "Open conversations",
        );
    });
}


// ============================================================
// START APPLICATION
// ============================================================

initialize();