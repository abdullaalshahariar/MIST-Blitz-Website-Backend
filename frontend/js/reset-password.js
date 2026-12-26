/* Page script for reset-password.html */

import api from "./api.js";
import { bindPasswordToggles, showStatus } from "./common.js";

document.addEventListener("DOMContentLoaded", () => {
  bindPasswordToggles();

  const resetForm = document.getElementById("reset-password-form");
  if (!resetForm) return;

  const successState = document.getElementById("success-state");
  const cardFooter = document.getElementById("card-footer");
  const submitButton = document.getElementById("submit-button");

  const params = new URLSearchParams(window.location.search);
  const token = params.get("token");

  if (!token) {
    showStatus("form-status", "Reset token is missing from the link.");
    if (submitButton) submitButton.disabled = true;
    return;
  }

  resetForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const formData = new FormData(resetForm);
    const newPassword = String(formData.get("new_password") || "");
    const confirmPassword = String(formData.get("confirm_password") || "");

    if (newPassword !== confirmPassword) {
      showStatus("form-status", "Passwords do not match!");
      return;
    }

    if (submitButton) submitButton.disabled = true;

    try {
      const response = await api.post(
        "/api/v1/auth/password/reset-confirm",
        {
          token,
          new_password: newPassword,
        }
      );

      if (response.data?.redirect_to) {
        window.location.href = response.data.redirect_to;
        return;
      }

      resetForm.hidden = true;
      if (cardFooter) cardFooter.hidden = true;
      if (successState) successState.hidden = false;
    } catch (error) {
      if (error.response) {
        const status = error.response.status;
        if (status === 422 || status === 400) {
          showStatus(
            "form-status",
            error.response.data?.detail || "The reset token is invalid/expired or the password does not meet requirements."
          );
        } else if (status === 429) {
          showStatus("form-status", "Too many attempts. Please try again later.");
        } else {
          showStatus("form-status", "Password reset failed. Please try again.");
        }
      } else {
        showStatus("form-status", "Unable to connect to the server. Please try again.");
      }

      if (submitButton) submitButton.disabled = false;
    }
  });
});
