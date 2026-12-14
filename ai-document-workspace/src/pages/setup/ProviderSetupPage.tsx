import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import {
  Alert,
  Box,
  Button,
  Card,
  CardActionArea,
  IconButton,
  InputAdornment,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material';

import VisibilityOutlinedIcon from '@mui/icons-material/VisibilityOutlined';
import VisibilityOffOutlinedIcon from '@mui/icons-material/VisibilityOffOutlined';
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

import { mockProviders, mockModels } from '../../mocks/data/providers';

const PROVIDER_LABELS: Record<AIProvider, string> = {
  openai: 'OpenAI',
  'azure-openai': 'Azure OpenAI',
  gemini: 'Google Gemini',
  anthropic: 'Anthropic',
};

function ProviderSetupPage() {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  const { selectedProvider, selectedModel } = useAppSelector(
    (state) => state.provider,
  );

  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [error, setError] = useState('');

  // Get models belonging to the selected provider.
  const availableModels = useMemo(() => {
    if (!selectedProvider) {
      return [];
    }

    return mockModels.filter((model) => model.provider === selectedProvider);
  }, [selectedProvider]);

  // Provider selection.
  const handleProviderSelect = (provider: AIProvider) => {
    dispatch(setSelectedProvider(provider));

    setApiKey('');
    setShowApiKey(false);
    setError('');
  };

  // Model selection.
  const handleModelChange = (modelId: string) => {
    dispatch(setSelectedModel(modelId));
    setError('');
  };

  // Mock provider configuration.
  const handleConfigure = () => {
    if (!selectedProvider) {
      setError('Please select an AI provider.');
      return;
    }

    if (!selectedModel) {
      setError('Please select a model.');
      return;
    }

    if (!apiKey.trim()) {
      setError('Please enter your API key.');
      return;
    }

    /*
     * UI-only simulation.
     *
     * The API key is not sent to a backend,
     * stored in Redux, or persisted anywhere.
     */
    dispatch(setProviderConfigured(true));

    navigate('/chat', { replace: true });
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
            STEP 1 OF 1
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
            Bring your own API key to power document analysis, conversations,
            and AI-generated artifacts.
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
              {mockProviders.map((provider) => {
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
                        handleProviderSelect(provider.id as AIProvider)
                      }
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

          {/* Model selection */}
          <Box>
            <Typography
              sx={{
                fontWeight: 700,
                mb: 1.5,
              }}
            >
              2. Select a model
            </Typography>

            <TextField
              select
              fullWidth
              size="medium"
              label="AI model"
              value={selectedModel ?? ''}
              disabled={!selectedProvider}
              onChange={(event) => handleModelChange(event.target.value)}
              helperText={
                selectedProvider
                  ? 'Choose the model you want DocSpace to use.'
                  : 'Choose a provider first.'
              }
            >
              {availableModels.map((model) => (
                <MenuItem key={model.id} value={model.id}>
                  <Box>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      {model.name}
                    </Typography>

                    <Typography variant="caption" color="text.secondary">
                      {model.description}
                    </Typography>
                  </Box>
                </MenuItem>
              ))}
            </TextField>
          </Box>

          {/* API key */}
          <Box>
            <Typography
              sx={{
                fontWeight: 700,
                mb: 1.5,
              }}
            >
              3. Enter your API key
            </Typography>

            <TextField
              fullWidth
              label="API key"
              placeholder="Enter your provider API key"
              type={showApiKey ? 'text' : 'password'}
              value={apiKey}
              onChange={(event) => {
                setApiKey(event.target.value);
                setError('');
              }}
              disabled={!selectedProvider}
              autoComplete="off"
              slotProps={{
                input: {
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton
                        aria-label={
                          showApiKey ? 'Hide API key' : 'Show API key'
                        }
                        onClick={() => setShowApiKey((current) => !current)}
                        edge="end"
                      >
                        {showApiKey ? (
                          <VisibilityOffOutlinedIcon />
                        ) : (
                          <VisibilityOutlinedIcon />
                        )}
                      </IconButton>
                    </InputAdornment>
                  ),
                },
              }}
              helperText={
                selectedProvider
                  ? `Use an API key from ${PROVIDER_LABELS[selectedProvider]}.`
                  : 'Choose a provider first.'
              }
            />
          </Box>

          {/* Validation error */}
          {error && <Alert severity="error">{error}</Alert>}

          {/* Configure button */}
          <Button
            variant="contained"
            size="large"
            fullWidth
            onClick={handleConfigure}
            disabled={!selectedProvider || !selectedModel || !apiKey.trim()}
            sx={{
              minHeight: 48,
              borderRadius: 2,
              fontWeight: 700,
              textTransform: 'none',
            }}
          >
            Connect provider and continue
          </Button>

          {/* Security information */}
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{
              display: 'block',
              textAlign: 'center',
            }}
          >
            Your credentials are not transmitted or saved in this UI preview.
          </Typography>
        </Stack>
      </Box>
    </Box>
  );
}

export default ProviderSetupPage;
