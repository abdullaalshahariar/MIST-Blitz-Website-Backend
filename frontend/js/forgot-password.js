/* Page script for forgot-password.html */

// Shared function from common.js — reused across multiple pages
import { showStatus } from "./common.js";
import api from "./api.js";

document.addEventListener("DOMContentLoaded", () => {
  const recoveryForm = document.getElementById("forgot-password-form");
  if (!recoveryForm) return;

  recoveryForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    
    const email = new FormData(recoveryForm).get("email");
    
    try{
      const response = await api.post(
        "/api/v1/auth/password/reset-request",
        {
          "redirect_to": "./reset-password.html",
          "email": String(email)
        }
      );

      showStatus("form-status", "Email Sent...");
    }
    catch(error){
      if (error.response) {
        const status = error.response.status;
        if (status === 429) {
            showStatus("form-status", "Too many login attempts. Please try again later.");
        }
        else if (status === 422) {
            showStatus("form-status", "Please check your submitted information.");
        }
        else {
            showStatus("form-status", "Login failed. Please try again.");
        }

      } else {
          showStatus("form-status", "Unable to connect to the server. Please try again.");
      }
    }
  });
});
