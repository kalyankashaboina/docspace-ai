import { API_BASE_URL, api } from "./api.js";
import { setCurrentUser } from "./state.js";

export async function initializeAuth() {
    try {
        const user = await api.getCurrentUser();

        setCurrentUser(user);

        return user;
    } catch {
        return null;
    }
}

export function redirectToGoogleLogin() {
    window.location.href = `${API_BASE_URL}/auth/google`;
}

export async function logout() {
    try {
        await api.logout();
    } finally {
        window.location.href = "/";
    }
}