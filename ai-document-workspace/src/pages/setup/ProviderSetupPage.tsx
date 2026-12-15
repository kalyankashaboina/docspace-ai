import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import {
  Box,
  Button,
  Card,
  CardActionArea,
  Chip,
  Stack,
  Typography,
} from '@mui/material';

import AutoAwesomeRoundedIcon from '@mui/icons-material/AutoAwesomeRounded';
import CheckCircleRoundedIcon from '@mui/icons-material/CheckCircleRounded';

import { useAppDispatch, useAppSelector } from '../../store/hooks';

import {
  setSelectedProvider,
  setSelectedModel,
  setProviderConfigured,
  skipProviderSetup,
  type AIProvider,
} from '../../store/slices/providerSlice';

import { providerOptions } from '../../config/providerCatalog';
import ProviderConfigDialog from '../../components/provider/ProviderConfigDialog';

function ProviderSetupPage() {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  const { selectedProvider } = useAppSelector((state) => state.provider);
  const [providerToConfigure, setProviderToConfigure] =
    useState<AIProvider | null>(null);

  const handleProviderOpen = (provider: AIProvider) => {
    dispatch(setSelectedProvider(provider));
    setProviderToConfigure(provider);
  };

  const handleProviderSaved = (provider: AIProvider, modelName: string) => {
    dispatch(setSelectedProvider(provider));
    dispatch(setSelectedModel(modelName));
    dispatch(setProviderConfigured(true));
  };

  // Skip provider configuration.
  const handleSkip = () => {
    dispatch(skipProviderSetup());

    navigate('/chat', { replace: true });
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
      {/* Header */}
      <Box
        component="header"
        sx={{
          height: 72,
          minHeight: 72,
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

        <Typography
          sx={{
            fontSize: 18,
            fontWeight: 700,
          }}
        >
          DocSpace
        </Typography>

        <Box sx={{ flex: 1 }} />

        <Button
          color="inherit"
          onClick={handleSkip}
          sx={{
            textTransform: 'none',
            fontWeight: 600,
          }}
        >
          Skip for now
        </Button>
      </Box>

      {/* Main content */}
      <Box
        component="main"
        sx={{
          width: '100%',
          maxWidth: 760,
          mx: 'auto',
          px: { xs: 2, sm: 3 },
          py: { xs: 4, md: 7 },
        }}
      >
        {/* Page heading */}
        <Stack spacing={1} sx={{ mb: 4 }}>
          <Typography
            variant="overline"
            color="primary.main"
            sx={{
              fontWeight: 700,
              letterSpacing: 1.2,
            }}
          >
            STEP 1 OF 2
          </Typography>

          <Typography
            variant="h4"
            sx={{
              fontWeight: 700,
              letterSpacing: '-0.04em',
              fontSize: {
                xs: 28,
                sm: 34,
              },
            }}
          >
            Connect your AI provider
          </Typography>

          <Typography color="text.secondary">
            Choose a provider to enter your model and API key. We’ll test the
            connection before saving your credentials.
          </Typography>
        </Stack>

        <Stack spacing={3}>
          {/* Provider selection */}
          <Box>
            <Typography
              sx={{
                fontWeight: 700,
                mb: 1.5,
              }}
            >
              1. Choose your provider
            </Typography>

            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: {
                  xs: '1fr',
                  sm: 'repeat(2, minmax(0, 1fr))',
                },
                gap: 1.5,
              }}
            >
              {providerOptions.map((provider) => {
                const isSelected = selectedProvider === provider.id;

                return (
                  <Card
                    key={provider.id}
                    variant="outlined"
                    sx={{
                      borderColor: isSelected ? 'primary.main' : 'divider',
                      bgcolor: isSelected
                        ? 'action.selected'
                        : 'background.paper',
                      borderRadius: 2,
                      transition: 'border-color 0.2s ease',
                    }}
                  >
                    <CardActionArea
                      onClick={() =>
                        !provider.comingSoon && handleProviderOpen(provider.id)
                      }
                      disabled={provider.comingSoon}
                      aria-haspopup="dialog"
                      sx={{
                        p: 2,
                        minHeight: 104,
                      }}
                    >
                      <Stack
                        direction="row"
                        spacing={1.5}
                        sx={{
                          alignItems: 'flex-start',
                        }}
                      >
                        <Box sx={{ flex: 1 }}>
                          <Typography
                            sx={{
                              fontWeight: 700,
                            }}
                          >
                            {provider.name}
                          </Typography>

                          <Typography
                            variant="body2"
                            color="text.secondary"
                            sx={{ mt: 0.5 }}
                          >
                            {provider.description}
                          </Typography>
                          {provider.comingSoon && (
                            <Chip
                              label="Coming soon"
                              size="small"
                              sx={{ mt: 1 }}
                            />
                          )}
                          {!provider.comingSoon && (
                            <Typography
                              variant="caption"
                              color="primary.main"
                              sx={{ mt: 0.75, fontWeight: 600 }}
                            >
                              Select to configure
                            </Typography>
                          )}
                        </Box>

                        {isSelected && (
                          <CheckCircleRoundedIcon
                            color="primary"
                            fontSize="small"
                          />
                        )}
                      </Stack>
                    </CardActionArea>
                  </Card>
                );
              })}
            </Box>
          </Box>
          <Typography variant="body2" color="text.secondary">
            Click any provider to open its setup form. You’ll see the connection
            result there before choosing to continue.
          </Typography>
        </Stack>
      </Box>
      {providerToConfigure && (
        <ProviderConfigDialog
          key={providerToConfigure}
          provider={providerToConfigure}
          onClose={() => setProviderToConfigure(null)}
          onSaved={handleProviderSaved}
          onContinue={() => navigate('/chat', { replace: true })}
        />
      )}
    </Box>
  );
}

export default ProviderSetupPage;
