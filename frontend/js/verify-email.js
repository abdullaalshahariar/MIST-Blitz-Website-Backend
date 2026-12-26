import api from "./api.js";
import { showStatus } from "./common.js";

document.addEventListener("DOMContentLoaded", () => {
    const verifyForm = document.getElementById("auth-form");
    if (!verifyForm) return;

    verifyForm.addEventListener("submit", async (e) => {
        e.preventDefault();

        const params = new URLSearchParams(window.location.search);
        const token = params.get("token");

        if (!token) {
            showStatus("form-status", "Verification token is missing from the link.");
            return;
        }

        try {
            const response = await api.post(
                "/api/v1/auth/email/verify-confirm",
                { token }
            );

            showStatus("form-status", response.data?.detail || "Email verified successfully!");

            if (response.data?.redirect_to) {
                window.location.href = response.data.redirect_to;
            }
        }
        catch (error) {
            if (error.response) {
                const status = error.response.status;

                if (status === 422 || status === 400) {
                    showStatus("form-status", "The token submitted is invalid or expired.");
                }
                else {
                    showStatus("form-status", "Email verification failed. Please try again.");
                }
            } else {
                showStatus("form-status", "Unable to connect to the server. Please try again.");
            }
        }
    });
});
