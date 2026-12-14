import { Box, Button, Paper, Stack, Typography } from '@mui/material';
import ErrorOutlineRoundedIcon from '@mui/icons-material/ErrorOutlineRounded';

interface ErrorBoundaryPageProps {
  onRetry?: () => void;
}

function ErrorBoundaryPage({ onRetry }: ErrorBoundaryPageProps) {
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
          maxWidth: 520,
          p: { xs: 3, sm: 5 },
          textAlign: 'center',
          borderRadius: 4,
        }}
      >
        <Stack spacing={2} sx={{ alignItems: 'center' }}>
          <ErrorOutlineRoundedIcon color="error" sx={{ fontSize: 52 }} />
          <Typography variant="h4" sx={{ fontWeight: 750 }}>
            Something went wrong
          </Typography>
          <Typography color="text.secondary">
            The page encountered an unexpected error. You can try rendering it
            again or return to the application.
          </Typography>
          <Stack direction="row" spacing={1}>
            <Button
              variant="contained"
              onClick={onRetry ?? (() => window.location.reload())}
            >
              Try again
            </Button>
            <Button
              variant="outlined"
              onClick={() => {
                window.location.href = '/chat';
              }}
            >
              Go to workspace
            </Button>
          </Stack>
        </Stack>
      </Paper>
    </Box>
  );
}
export default ErrorBoundaryPage;
