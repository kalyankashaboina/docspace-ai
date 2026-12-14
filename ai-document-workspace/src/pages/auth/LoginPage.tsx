import { Box, Button, Paper, Typography } from '@mui/material';

import GoogleIcon from '@mui/icons-material/Google';
import AutoAwesomeRoundedIcon from '@mui/icons-material/AutoAwesomeRounded';

import env from '../../config/env';

function LoginPage() {
  const handleGoogleLogin = () => {
    window.location.assign(`${env.API_BASE_URL}/auth/google`);
  };

  return (
    <Box
      sx={{
        minHeight: '100dvh',
        display: 'flex',
        flexDirection: 'column',
        bgcolor: 'background.default',
      }}
    >
      {/* Brand */}
      <Box
        sx={{
          height: 72,
          px: { xs: 3, md: 6 },
          display: 'flex',
          alignItems: 'center',
          borderBottom: 1,
          borderColor: 'divider',
        }}
      >
        <Box
          sx={{
            width: 36,
            height: 36,
            display: 'grid',
            placeItems: 'center',
            borderRadius: 2,
            bgcolor: 'primary.main',
            color: '#fff',
            mr: 1.5,
          }}
        >
          <AutoAwesomeRoundedIcon />
        </Box>

        <Typography sx={{ fontSize: 18, fontWeight: 700 }}>DocSpace</Typography>
      </Box>

      {/* Login content */}
      <Box
        sx={{
          flex: 1,
          display: 'grid',
          placeItems: 'center',
          p: 3,
        }}
      >
        <Paper
          elevation={0}
          sx={{
            width: '100%',
            maxWidth: 400,
            p: { xs: 3, sm: 4 },
            border: 1,
            borderColor: 'divider',
            borderRadius: 3,
            textAlign: 'center',
            bgcolor: 'background.paper',
          }}
        >
          <Box
            sx={{
              width: 54,
              height: 54,
              mx: 'auto',
              mb: 3,
              display: 'grid',
              placeItems: 'center',
              borderRadius: 3,
              bgcolor: 'action.hover',
              color: 'primary.main',
            }}
          >
            <AutoAwesomeRoundedIcon fontSize="large" />
          </Box>

          <Typography variant="h5" sx={{ fontWeight: 700 }}>
            Welcome to DocSpace
          </Typography>

          <Typography
            color="text.secondary"
            variant="body2"
            sx={{ mt: 1, mb: 4 }}
          >
            Sign in to access your AI document workspace.
          </Typography>

          <Button
            fullWidth
            variant="outlined"
            onClick={handleGoogleLogin}
            startIcon={<GoogleIcon />}
            sx={{
              minHeight: 48,
              borderRadius: 2,
              borderColor: 'divider',
              color: 'text.primary',
              fontWeight: 600,
              '&:hover': {
                borderColor: 'primary.main',
                bgcolor: 'action.hover',
              },
            }}
          >
            Continue with Google
          </Button>

          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ display: 'block', mt: 2.5 }}
          >
            Secure sign-in with your Google account
          </Typography>
        </Paper>
      </Box>

      {/* Footer */}
      <Box sx={{ py: 2, textAlign: 'center' }}>
        <Typography variant="caption" color="text.secondary">
          © 2026 DocSpace
        </Typography>
      </Box>
    </Box>
  );
}

export default LoginPage;
