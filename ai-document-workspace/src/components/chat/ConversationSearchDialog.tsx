import { useMemo, useState } from 'react';

import { Close, Search, ChatBubbleOutlined } from '@mui/icons-material';

import {
  Avatar,
  Box,
  Chip,
  Dialog,
  DialogContent,
  DialogTitle,
  IconButton,
  InputAdornment,
  List,
  ListItemButton,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material';

import { useAppDispatch, useAppSelector } from '../../store/hooks';

import {
  setActiveConversation,
  setConversationSearchOpen,
} from '../../store/slices/chatSlice';

function formatConversationDate(dateValue: string): string {
  const date = new Date(dateValue);

  if (Number.isNaN(date.getTime())) {
    return '';
  }

  const now = new Date();

  const isToday = date.toDateString() === now.toDateString();

  if (isToday) {
    return date.toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
    });
  }

  return date.toLocaleDateString([], {
    month: 'short',
    day: 'numeric',
  });
}

function ConversationSearchDialog() {
  const dispatch = useAppDispatch();

  const conversations = useAppSelector((state) => state.chat.conversations);

  const messagesByConversation = useAppSelector(
    (state) => state.chat.messagesByConversation,
  );

  const isOpen = useAppSelector((state) => state.chat.isConversationSearchOpen);

  const [searchTerm, setSearchTerm] = useState('');

  const normalizedSearch = searchTerm.trim().toLowerCase();

  const filteredConversations = useMemo(() => {
    if (!normalizedSearch) {
      return [...conversations].sort(
        (a, b) =>
          new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime(),
      );
    }

    return conversations
      .map((conversation) => {
        const conversationMessages =
          messagesByConversation[conversation.id] ?? [];

        const matchingMessages = conversationMessages.filter((message) =>
          message.content.toLowerCase().includes(normalizedSearch),
        );

        const titleMatches = conversation.title
          .toLowerCase()
          .includes(normalizedSearch);

        const previewMatches = (conversation.preview ?? '')
          .toLowerCase()
          .includes(normalizedSearch);

        return {
          conversation,
          matchingMessages,
          matches:
            titleMatches || previewMatches || matchingMessages.length > 0,
        };
      })
      .filter((result) => result.matches)
      .sort(
        (a, b) =>
          new Date(b.conversation.updatedAt).getTime() -
          new Date(a.conversation.updatedAt).getTime(),
      );
  }, [conversations, messagesByConversation, normalizedSearch]);

  const handleClose = () => {
    dispatch(setConversationSearchOpen(false));
    setSearchTerm('');
  };

  const handleSelectConversation = (conversationId: string) => {
    dispatch(setActiveConversation(conversationId));
    handleClose();
  };

  return (
    <Dialog
      open={isOpen}
      onClose={handleClose}
      fullWidth
      maxWidth="sm"
      slotProps={{
        paper: {
          sx: {
            borderRadius: 3,
            minHeight: 420,
            maxHeight: 620,
          },
        },
      }}
    >
      <DialogTitle sx={{ pb: 1 }}>
        <Stack
          direction="row"
          sx={{
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <Box>
            <Typography variant="h6" sx={{ fontWeight: 700 }}>
              Search conversations
            </Typography>

            <Typography variant="body2" color="text.secondary">
              Find conversations and messages from your history.
            </Typography>
          </Box>

          <IconButton
            onClick={handleClose}
            aria-label="Close conversation search"
          >
            <Close />
          </IconButton>
        </Stack>
      </DialogTitle>

      <DialogContent sx={{ pt: 2 }}>
        <TextField
          fullWidth
          autoFocus
          size="medium"
          placeholder="Search conversations or messages..."
          value={searchTerm}
          onChange={(event) => setSearchTerm(event.target.value)}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <Search color="action" />
                </InputAdornment>
              ),
              endAdornment: searchTerm && (
                <InputAdornment position="end">
                  <IconButton
                    size="small"
                    onClick={() => setSearchTerm('')}
                    aria-label="Clear search"
                  >
                    <Close fontSize="small" />
                  </IconButton>
                </InputAdornment>
              ),
            },
          }}
        />

        <Box sx={{ mt: 2 }}>
          <Stack
            direction="row"
            sx={{
              alignItems: 'center',
              justifyContent: 'space-between',
              mb: 1,
            }}
          >
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ fontWeight: 600 }}
            >
              {normalizedSearch ? 'SEARCH RESULTS' : 'RECENT CONVERSATIONS'}
            </Typography>

            <Typography variant="caption" color="text.secondary">
              {filteredConversations.length} found
            </Typography>
          </Stack>

          {filteredConversations.length > 0 ? (
            <List disablePadding>
              {filteredConversations.map((result) => {
                const conversation =
                  'conversation' in result ? result.conversation : result;

                const matchingMessages =
                  'matchingMessages' in result ? result.matchingMessages : [];

                const hasMessageMatch = matchingMessages.length > 0;

                const subtitle = hasMessageMatch
                  ? matchingMessages[0].content
                  : conversation.preview || 'No message preview available';

                return (
                  <ListItemButton
                    key={conversation.id}
                    onClick={() => handleSelectConversation(conversation.id)}
                    sx={{
                      px: 1.5,
                      py: 1.5,
                      borderRadius: 2,
                      alignItems: 'flex-start',
                      gap: 1.5,
                      '&:hover': {
                        bgcolor: 'action.hover',
                      },
                    }}
                  >
                    <Avatar
                      sx={{
                        width: 36,
                        height: 36,
                        bgcolor: 'action.selected',
                        color: 'text.secondary',
                      }}
                    >
                      <ChatBubbleOutlined fontSize="small" />
                    </Avatar>

                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Stack
                        direction="row"
                        sx={{
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: 1,
                        }}
                      >
                        <Typography
                          variant="body2"
                          noWrap
                          sx={{ fontWeight: 600 }}
                        >
                          {conversation.title}
                        </Typography>

                        <Typography
                          variant="caption"
                          color="text.secondary"
                          sx={{ flexShrink: 0 }}
                        >
                          {formatConversationDate(conversation.updatedAt)}
                        </Typography>
                      </Stack>

                      <Typography
                        variant="body2"
                        color="text.secondary"
                        sx={{
                          mt: 0.5,
                          overflow: 'hidden',
                          display: '-webkit-box',
                          WebkitLineClamp: 2,
                          WebkitBoxOrient: 'vertical',
                          overflowWrap: 'anywhere',
                        }}
                      >
                        {subtitle}
                      </Typography>

                      {hasMessageMatch && (
                        <Chip
                          size="small"
                          label={`${matchingMessages.length} matching message${
                            matchingMessages.length === 1 ? '' : 's'
                          }`}
                          sx={{ mt: 1 }}
                        />
                      )}
                    </Box>
                  </ListItemButton>
                );
              })}
            </List>
          ) : (
            <Paper
              variant="outlined"
              sx={{
                mt: 2,
                p: 4,
                borderRadius: 3,
                textAlign: 'center',
              }}
            >
              <Search
                sx={{
                  fontSize: 36,
                  color: 'text.disabled',
                  mb: 1,
                }}
              />

              <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                No conversations found
              </Typography>

              <Typography
                variant="body2"
                color="text.secondary"
                sx={{ mt: 0.5 }}
              >
                {normalizedSearch
                  ? 'Try another search term.'
                  : 'Your conversations will appear here.'}
              </Typography>
            </Paper>
          )}
        </Box>
      </DialogContent>
    </Dialog>
  );
}

export default ConversationSearchDialog;
