import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import {
  Alert,
  Box,
  Button,
  Card,
  CardActionArea,
  Chip,
  IconButton,
  InputAdornment,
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

import { providerOptions } from '../../config/providerCatalog';
import ApiErrorAlert from '../../components/common/ApiErrorAlert/ApiErrorAlert';
import { useSaveProviderConfigMutation } from '../../store/api/providerApi';

function ProviderSetupPage() {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  const { selectedProvider, selectedModel } = useAppSelector(
    (state) => state.provider,
  );

  const [endpoint, setEndpoint] = useState('');
  const [apiVersion, setApiVersion] = useState('2024-10-21');
  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [error, setError] = useState('');
  const [saveProviderConfig, { error: requestError, isLoading }] =
    useSaveProviderConfigMutation();

  // Provider selection.
  const handleProviderSelect = (provider: AIProvider) => {
    dispatch(setSelectedProvider(provider));

    setApiKey('');
    setShowApiKey(false);
    setError('');
  };

  const handleConfigure = async () => {
    setError('');
    if (selectedProvider !== 'azure-openai') {
      setError('Azure OpenAI is the only provider available right now.');
      return;
    }
    if (!selectedModel?.trim()) {
      setError('Please enter your Azure deployment name.');
      return;
    }
    if (!endpoint.trim()) {
      setError('Please enter your Azure OpenAI endpoint.');
      return;
    }
    if (!apiKey.trim()) {
      setError('Please enter your API key.');
      return;
    }

    const result = await saveProviderConfig({
      provider: 'azure-openai',
      deployment_name: selectedModel.trim(),
      endpoint: endpoint.trim(),
      api_version: apiVersion.trim(),
      api_key: apiKey,
    });
    if ('error' in result) {
      return;
    }

    dispatch(setSelectedProvider('azure-openai'));
    dispatch(setSelectedModel(selectedModel.trim()));
    dispatch(setProviderConfigured(true));
    setApiKey('');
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
            and document retrieval.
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
                        !provider.comingSoon &&
                        handleProviderSelect(provider.id)
                      }
                      disabled={provider.comingSoon}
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
            <Typography sx={{ fontWeight: 700, mb: 1.5 }}>
              2. Enter your Azure resource details
            </Typography>

            <Stack spacing={2}>
              <TextField
                fullWidth
                label="Azure OpenAI endpoint"
                placeholder="https://your-resource.openai.azure.com"
                value={endpoint}
                onChange={(event) => setEndpoint(event.target.value)}
                disabled={selectedProvider !== 'azure-openai'}
                autoComplete="url"
                helperText="Use the HTTPS endpoint shown in your Azure OpenAI resource."
              />
              <TextField
                fullWidth
                label="Azure deployment name"
                placeholder="your-deployment-name"
                value={selectedModel ?? ''}
                onChange={(event) =>
                  dispatch(setSelectedModel(event.target.value))
                }
                disabled={selectedProvider !== 'azure-openai'}
                autoComplete="off"
                helperText="Enter the exact deployment name configured in Azure."
              />
              <TextField
                fullWidth
                label="API version"
                value={apiVersion}
                onChange={(event) => setApiVersion(event.target.value)}
                disabled={selectedProvider !== 'azure-openai'}
                autoComplete="off"
              />
            </Stack>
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
              helperText="The key is encrypted on the server and is never returned to the browser."
            />
          </Box>

          {/* Validation error */}
          {error && <Alert severity="error">{error}</Alert>}
          {requestError && <ApiErrorAlert error={requestError} />}

          {/* Configure button */}
          <Button
            variant="contained"
            size="large"
            fullWidth
            onClick={handleConfigure}
            disabled={
              selectedProvider !== 'azure-openai' ||
              !selectedModel?.trim() ||
              !endpoint.trim() ||
              !apiVersion.trim() ||
              !apiKey.trim() ||
              isLoading
            }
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
            Your key is sent to DocSpace over HTTPS, encrypted before database
            storage, and used only for your Azure OpenAI requests.
          </Typography>
        </Stack>
      </Box>
    </Box>
  );
}

export default ProviderSetupPage;
