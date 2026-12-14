const env = {
  API_BASE_URL: (import.meta.env.VITE_API_BASE_URL ?? '/api').replace(
    /\/+$/,
    '',
  ),
};

export default env;
