import axios from "./libraries/axios.js";

const api = axios.create({
    baseURL: "",
    withCredentials: true,
    xsrfCookieName: "csrf_token",
    xsrfHeaderName: "X-CSRF-Token",
});

export default api;