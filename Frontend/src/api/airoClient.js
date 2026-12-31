import api from "./axios";

export { api };

export const rows = (data) => {
    return Array.isArray(data)
        ? data
        : data?.results || [];
};

export const errorText = (error) => {

    const data = error.response?.data;

    if (typeof data === "string") {
        return `Request failed (${error.response.status})`;
    }

    return data
        ? JSON.stringify(data)
        : error.message || "Request failed";
};
