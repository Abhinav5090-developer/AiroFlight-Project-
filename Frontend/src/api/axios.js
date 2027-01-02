import axios from "axios";

const configuredBaseURL = import.meta.env.VITE_API_URL?.trim();
const baseURL = (configuredBaseURL || "https://api.abhinavmetrix.site/api")
    .replace(/\/+$/, "");

const publicApi = axios.create({
    baseURL,
    timeout: 15000,
});

const api = axios.create({
    baseURL,
    timeout: 15000,
});

const adminApi = axios.create({
    baseURL,
    timeout: 15000,
});

function configureAuth(client, role, refreshPath) {

    client.interceptors.request.use((config) => {

        const token = localStorage.getItem(`${role}_access`);

        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
        console.log("API Authentication:", role, Boolean(token));

        return config;
    });

    client.interceptors.response.use(
        (response) => response,

        async (error) => {

            const originalRequest = error.config;

            if (
                originalRequest &&
                error.response?.status === 401 &&
                !originalRequest._retry
            ) {
                originalRequest._retry = true;

                const refresh = localStorage.getItem(
                    `${role}_refresh`
                );

                if (refresh) {

                    try {

                        const response = await publicApi.post(
                            refreshPath,
                            { refresh }
                        );

                        const access = response.data.access;

                        localStorage.setItem(
                            `${role}_access`, access
                        );

                        if (response.data.refresh) {
                            localStorage.setItem(
                                `${role}_refresh`,
                                response.data.refresh
                            );
                        }

                        originalRequest.headers.Authorization =
                            `Bearer ${access}`;

                        return client(originalRequest);

                    } catch {
                        // Session expired or refresh rejected.
                    }
                }

                localStorage.removeItem(`${role}_access`);
                localStorage.removeItem(`${role}_refresh`);

                window.location.href =
                    role === "admin" ? "/admin/login" : "/login";
            }

            return Promise.reject(error);
        }
    );
}

configureAuth(api, "customer", "/accounts/token/refresh/");
configureAuth(adminApi, "admin", "/admin/token/refresh/");

export { adminApi, publicApi };
export default api;
