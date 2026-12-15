const env = {
  API_BASE_URL: (import.meta.env.API_BASE_URL ?? '/api').replace(/\/+$/, ''),
};

export default env;
