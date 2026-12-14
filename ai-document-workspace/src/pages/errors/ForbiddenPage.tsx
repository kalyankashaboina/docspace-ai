import { Box, Button, Paper, Stack, Typography } from '@mui/material';
import BlockOutlinedIcon from '@mui/icons-material/BlockOutlined';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';

function ForbiddenPage() {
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
          <BlockOutlinedIcon color="error" sx={{ fontSize: 52 }} />
          <Typography variant="h2" sx={{ fontWeight: 800, letterSpacing: -2 }}>
            403
          </Typography>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>
            You do not have access
          </Typography>
          <Typography color="text.secondary">
            You are signed in, but your account is not allowed to access this
            resource. Contact your workspace administrator if you believe this
            is incorrect.
          </Typography>
          <Button
            variant="contained"
            onClick={() => navigate(ROUTES.CHAT, { replace: true })}
          >
            Back to workspace
          </Button>
        </Stack>
      </Paper>
    </Box>
  );
}
export default ForbiddenPage;
