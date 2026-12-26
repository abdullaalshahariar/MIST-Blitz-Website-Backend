/* Page script for signup.html */

import api from "./api.js";

// Shared function from common.js — reused across multiple pages
import {bindPasswordToggles, showStatus } from "./common.js";

document.addEventListener("DOMContentLoaded", () => {
  bindPasswordToggles();

  const signupForm = document.getElementById("signup-form");
  if (!signupForm) return;

  signupForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    
    const formData = new FormData(signupForm);
    const fullName = formData.get("fullname");
    const username = formData.get("username");
    const email = formData.get("email");
    const password = formData.get("password");
    const confirmPassword = formData.get("confirm_password");
    //match password
    if(password != confirmPassword){
      showStatus("form-status", "Passwords do not match!");
      return;  
    }

    //call api to signup the user
    try{
      const response = await api.post(
        "/api/v1/users/",
        {
          "name": fullName,
          "username": username,
          "email": email,
          "password": password
        }
      )

      showStatus("form-status", "Signup Successful! Verify Email!!")

      await api.post(
        "/api/v1/auth/email/verify-request",
        {
          "redirect_to": "/frontend/login.html",
          "email": email
        }
      );
    }
    catch(error){
      if (error.response) {
        const status = error.response.status;
        if (status === 422) {
          showStatus("form-status", "Please check your submitted information.");
        } else if (status === 429) {
          showStatus("form-status", "Too many requests. Please try again later.");
        } else {
          showStatus("form-status", error.response.data?.detail || "Signup failed. Please try again.");
        }
      } else {
        showStatus("form-status", "Unable to connect to the server. Please try again.");
      }
    }

    // Common helper: displays API response or validation message
    // showStatus("form-status", "API handler not connected yet.");
  });
});
