export const typography = {
  fontFamily: ['Inter', 'Roboto', 'Arial', 'sans-serif'].join(','),

  h1: {
    fontSize: '2rem',
    fontWeight: 700,
    lineHeight: 1.3,
  },

  h2: {
    fontSize: '1.75rem',
    fontWeight: 700,
    lineHeight: 1.35,
  },

  h3: {
    fontSize: '1.5rem',
    fontWeight: 600,
    lineHeight: 1.4,
  },

  h4: {
    fontSize: '1.25rem',
    fontWeight: 600,
  },

  h5: {
    fontSize: '1.125rem',
    fontWeight: 600,
  },

  h6: {
    fontSize: '1rem',
    fontWeight: 600,
  },

  body1: {
    fontSize: '0.9375rem',
    lineHeight: 1.6,
  },

  body2: {
    fontSize: '0.875rem',
    lineHeight: 1.6,
  },

  button: {
    fontSize: '0.875rem',
    fontWeight: 600,
    textTransform: 'none' as const,
  },
};
