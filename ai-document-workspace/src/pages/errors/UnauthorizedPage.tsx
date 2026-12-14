import { Box, Button, Paper, Stack, Typography } from '@mui/material';
import LockOutlinedIcon from '@mui/icons-material/LockOutlined';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';

function UnauthorizedPage() {
  const navigate = useNavigate();
  return (
    <Box
      sx={{
        minHeight: '100dvh',
        display: 'grid',
        placeItems: 'center',
        p: 3,
        bgcolor: 'background.default',
      }}
    >
      <Paper
        variant="outlined"
        sx={{
          width: '100%',
          maxWidth: 480,
          p: { xs: 3, sm: 5 },
          textAlign: 'center',
          borderRadius: 4,
        }}
      >
        <Stack spacing={2} sx={{ alignItems: 'center' }}>
          <LockOutlinedIcon color="warning" sx={{ fontSize: 52 }} />
          <Typography variant="h2" sx={{ fontWeight: 800, letterSpacing: -2 }}>
            401
          </Typography>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>
            Authentication required
          </Typography>
          <Typography color="text.secondary">
            Your session is missing or has expired. Sign in to continue to your
            workspace.
          </Typography>
          <Button
            variant="contained"
            onClick={() => navigate(ROUTES.LOGIN, { replace: true })}
          >
            Go to sign in
          </Button>
        </Stack>
      </Paper>
    </Box>
  );
}
export default UnauthorizedPage;
