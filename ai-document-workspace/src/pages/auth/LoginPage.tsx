import { Box, Button, Paper, Stack, Typography } from '@mui/material';
import GoogleIcon from '@mui/icons-material/Google';
import AutoAwesomeRoundedIcon from '@mui/icons-material/AutoAwesomeRounded';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import SecurityRoundedIcon from '@mui/icons-material/SecurityRounded';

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
      <Box
        sx={{
          minHeight: 68,
          px: { xs: 2.5, md: 5 },
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: 1,
          borderColor: 'divider',
          bgcolor: 'background.paper',
        }}
      >
        <Stack direction="row" spacing={1.25} sx={{ alignItems: 'center' }}>
          <Box
            sx={{
              width: 36,
              height: 36,
              display: 'grid',
              placeItems: 'center',
              borderRadius: 2.25,
              background: 'linear-gradient(135deg, #8177ff, #5546e8)',
              color: '#fff',
            }}
          >
            <AutoAwesomeRoundedIcon fontSize="small" />
          </Box>
          <Box>
            <Typography sx={{ fontSize: 16, fontWeight: 750, lineHeight: 1.3 }}>
              DocSpace
            </Typography>
            <Typography variant="caption" color="text.secondary">
              AI document workspace
            </Typography>
          </Box>
        </Stack>
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ display: { xs: 'none', sm: 'block' } }}
        >
          Secure sign-in
        </Typography>
      </Box>

      <Box
        component="main"
        sx={{
          flex: 1,
          width: '100%',
          maxWidth: 1240,
          mx: 'auto',
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', md: '1.1fr 0.9fr' },
          alignItems: 'center',
          gap: { xs: 3, md: 7 },
          px: { xs: 2, sm: 4, lg: 6 },
          py: { xs: 3, md: 5 },
        }}
      >
        <Box
          sx={{
            position: 'relative',
            overflow: 'hidden',
            minHeight: { xs: 210, md: 390 },
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            p: { xs: 3, sm: 4, md: 5 },
            border: 1,
            borderColor: 'divider',
            borderRadius: 4,
            background:
              'radial-gradient(circle at 90% 10%, rgba(129, 119, 255, 0.22), transparent 34%), linear-gradient(145deg, #fff, #f1f0ff)',
          }}
        >
          <Box
            sx={{
              width: 44,
              height: 44,
              mb: 2.5,
              display: 'grid',
              placeItems: 'center',
              borderRadius: 2.5,
              bgcolor: 'primary.main',
              color: 'primary.contrastText',
            }}
          >
            <AutoAwesomeRoundedIcon />
          </Box>
          <Typography
            variant="h3"
            sx={{
              maxWidth: 520,
              fontSize: { xs: 26, md: 34 },
              fontWeight: 750,
              letterSpacing: '-0.04em',
              lineHeight: 1.18,
            }}
          >
            Your documents, ready for a conversation.
          </Typography>
          <Typography
            color="text.secondary"
            sx={{ maxWidth: 460, mt: 1.5, lineHeight: 1.7 }}
          >
            Bring your files together, ask better questions, and get useful
            answers grounded in your own knowledge.
          </Typography>
          <Stack spacing={1.5} sx={{ mt: 3.5 }}>
            {[
              {
                icon: <DescriptionOutlinedIcon fontSize="small" />,
                label: 'Keep your documents organized in one workspace',
              },
              {
                icon: <SearchRoundedIcon fontSize="small" />,
                label: 'Find answers across your uploaded files',
              },
              {
                icon: <SecurityRoundedIcon fontSize="small" />,
                label: 'Sign in securely with your Google account',
              },
            ].map((feature) => (
              <Stack
                key={feature.label}
                direction="row"
                spacing={1.25}
                sx={{ alignItems: 'center', color: 'text.secondary' }}
              >
                <Box sx={{ display: 'flex', color: 'primary.main' }}>
                  {feature.icon}
                </Box>
                <Typography variant="body2">{feature.label}</Typography>
              </Stack>
            ))}
          </Stack>
        </Box>

        <Paper
          elevation={0}
          variant="outlined"
          sx={{
            width: '100%',
            maxWidth: 420,
            justifySelf: { xs: 'stretch', md: 'center' },
            p: { xs: 3, sm: 4 },
            borderRadius: 3,
            bgcolor: 'background.paper',
          }}
        >
          <Typography variant="h5" sx={{ fontWeight: 750 }}>
            Welcome back
          </Typography>
          <Typography color="text.secondary" variant="body2" sx={{ mt: 0.75 }}>
            Sign in to continue to your workspace.
          </Typography>
          <Box
            sx={{
              display: 'grid',
              placeItems: 'center',
              width: 52,
              height: 52,
              mt: 3.5,
              mb: 2.5,
              borderRadius: 2.5,
              bgcolor: 'action.hover',
              color: 'primary.main',
            }}
          >
            <AutoAwesomeRoundedIcon />
          </Box>
          <Button
            fullWidth
            variant="contained"
            onClick={handleGoogleLogin}
            startIcon={<GoogleIcon />}
            sx={{
              minHeight: 46,
              borderRadius: 2.25,
              fontWeight: 600,
            }}
          >
            Continue with Google
          </Button>
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ display: 'block', mt: 2, textAlign: 'center' }}
          >
            By continuing, you’ll sign in securely with Google.
          </Typography>
        </Paper>
      </Box>

      <Box
        component="footer"
        sx={{
          px: 2.5,
          py: 1.5,
          borderTop: 1,
          borderColor: 'divider',
          textAlign: 'center',
          bgcolor: 'background.paper',
        }}
      >
        <Typography variant="caption" color="text.secondary">
          DocSpace · Your AI-powered document workspace
        </Typography>
      </Box>
    </Box>
  );
}

export default LoginPage;
