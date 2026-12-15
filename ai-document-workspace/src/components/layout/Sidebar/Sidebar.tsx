import { useEffect, useState, type FormEvent, type MouseEvent } from 'react';
import {
  Alert,
  Avatar,
  Box,
  Button,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import AddRoundedIcon from '@mui/icons-material/AddRounded';
import AutoAwesomeOutlinedIcon from '@mui/icons-material/AutoAwesomeOutlined';
import ChevronLeftRoundedIcon from '@mui/icons-material/ChevronLeftRounded';
import ChevronRightRoundedIcon from '@mui/icons-material/ChevronRightRounded';
import ChatBubbleOutlineRoundedIcon from '@mui/icons-material/ChatBubbleOutlineRounded';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import MoreHorizRoundedIcon from '@mui/icons-material/MoreHorizRounded';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import SettingsOutlinedIcon from '@mui/icons-material/SettingsOutlined';
import CloseRoundedIcon from '@mui/icons-material/CloseRounded';
import EditOutlinedIcon from '@mui/icons-material/EditOutlined';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import LogoutRoundedIcon from '@mui/icons-material/LogoutRounded';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';

import { ROUTES } from '../../../constants/routes';
import {
  useDeleteConversationMutation,
  useGetConversationsQuery,
  useUpdateConversationMutation,
  type BackendConversation,
} from '../../../store/api/conversationApi';
import {
  useGetCurrentUserQuery,
  useLogoutMutation,
} from '../../../store/api/authApi';
import { baseApi } from '../../../store/api/baseApi';
import { useAppDispatch } from '../../../store/hooks';
import ApiErrorAlert from '../../common/ApiErrorAlert/ApiErrorAlert';
import './Sidebar.scss';

const navigationItems = [
  { label: 'Documents', path: ROUTES.DOCUMENTS, icon: DescriptionOutlinedIcon },
];

type DialogMode = 'rename' | 'delete' | null;

function getUserInitials(name: string | undefined, email: string | undefined) {
  const nameParts = name?.trim().split(/\s+/).filter(Boolean) ?? [];
  if (nameParts.length) {
    return nameParts
      .slice(0, 2)
      .map((part) => part[0].toUpperCase())
      .join('');
  }

  return email?.trim().charAt(0).toUpperCase() || 'U';
}

function getErrorMessage(error: unknown, fallback: string): string {
  if (typeof error === 'string') return error;

  if (error && typeof error === 'object') {
    const data = 'data' in error ? error.data : undefined;

    if (data && typeof data === 'object' && 'detail' in data) {
      const detail = data.detail;
      if (typeof detail === 'string') return detail;
    }

    if (data && typeof data === 'object' && 'message' in data) {
      const message = data.message;
      if (typeof message === 'string') return message;
    }

    if ('message' in error && typeof error.message === 'string') {
      return error.message;
    }
  }

  return fallback;
}

function Sidebar() {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const [collapsed, setCollapsed] = useState(
    () => window.matchMedia('(max-width: 600px)').matches,
  );
  const activeConversationId = searchParams.get('conversationId');

  const [searchOpen, setSearchOpen] = useState(false);
  const [searchInput, setSearchInput] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [menuAnchor, setMenuAnchor] = useState<HTMLElement | null>(null);
  const [profileMenuAnchor, setProfileMenuAnchor] =
    useState<HTMLElement | null>(null);
  const [logoutError, setLogoutError] = useState('');
  const [selectedConversation, setSelectedConversation] =
    useState<BackendConversation | null>(null);
  const [dialogMode, setDialogMode] = useState<DialogMode>(null);
  const [renameTitle, setRenameTitle] = useState('');
  const [actionError, setActionError] = useState('');
  const [logout, { isLoading: isLoggingOut }] = useLogoutMutation();
  const {
    data: currentUser,
    isLoading: isUserLoading,
    isError: isUserError,
  } = useGetCurrentUserQuery();
  const accountName =
    currentUser?.name.trim() ||
    currentUser?.email.split('@')[0] ||
    (isUserLoading ? 'Loading account…' : 'Your account');
  const accountEmail =
    currentUser?.email ||
    (isUserLoading
      ? 'Loading profile…'
      : isUserError
        ? 'Profile unavailable'
        : '');

  const handleProfileMenuOpen = (event: MouseEvent<HTMLButtonElement>) => {
    setLogoutError('');
    setProfileMenuAnchor(event.currentTarget);
  };

  const handleLogout = async () => {
    setLogoutError('');

    try {
      await logout().unwrap();
      dispatch(baseApi.util.resetApiState());
      navigate(ROUTES.LOGIN, { replace: true });
    } catch (error) {
      setLogoutError(
        getErrorMessage(error, 'Could not log out. Please try again.'),
      );
    }
  };

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedSearch(searchInput.trim());
    }, 350);

    return () => window.clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    const mediaQuery = window.matchMedia('(max-width: 600px)');
    const updateCollapsed = () => setCollapsed(mediaQuery.matches);

    mediaQuery.addEventListener('change', updateCollapsed);
    return () => mediaQuery.removeEventListener('change', updateCollapsed);
  }, []);

  const queryArg = debouncedSearch ? { search: debouncedSearch } : undefined;

  const {
    data: conversationsResponse,
    isLoading,
    isFetching,
    isError,
    error,
    refetch,
  } = useGetConversationsQuery(queryArg);

  const conversations = conversationsResponse?.data ?? [];

  const [updateConversation, updateState] = useUpdateConversationMutation();
  const [deleteConversation, deleteState] = useDeleteConversationMutation();

  const visibleConversations = conversations;

  const isActionLoading = updateState.isLoading || deleteState.isLoading;

  const handleNewChat = () => {
    navigate(ROUTES.CHAT);
  };

  const handleConversationClick = (id: string) => {
    const params = new URLSearchParams({ conversationId: id });
    navigate(`${ROUTES.CHAT}?${params.toString()}`);
  };

  const handleMenuOpen = (
    event: MouseEvent<HTMLElement>,
    conversation: BackendConversation,
  ) => {
    event.stopPropagation();
    setSelectedConversation(conversation);
    setRenameTitle(conversation.title);
    setActionError('');
    setMenuAnchor(event.currentTarget);
  };

  const openActionDialog = (mode: Exclude<DialogMode, null>) => {
    setMenuAnchor(null);
    setActionError('');
    setDialogMode(mode);
  };

  const closeActionDialog = () => {
    if (isActionLoading) return;
    setDialogMode(null);
    setSelectedConversation(null);
    setActionError('');
  };

  const handleRename = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!selectedConversation) return;

    const title = renameTitle.trim();
    if (!title) {
      setActionError('Conversation title cannot be empty.');
      return;
    }

    if (title === selectedConversation.title) {
      closeActionDialog();
      return;
    }

    setActionError('');

    try {
      await updateConversation({
        conversationId: selectedConversation.id,
        body: { title },
      }).unwrap();

      closeActionDialog();
    } catch (mutationError) {
      setActionError(
        getErrorMessage(mutationError, 'Unable to rename this conversation.'),
      );
    }
  };

  const handleDelete = async () => {
    if (!selectedConversation) return;

    setActionError('');

    try {
      await deleteConversation(selectedConversation.id).unwrap();

      if (activeConversationId === selectedConversation.id) {
        navigate(ROUTES.CHAT);
      }

      closeActionDialog();
    } catch (mutationError) {
      setActionError(
        getErrorMessage(mutationError, 'Unable to delete this conversation.'),
      );
    }
  };

  const handleSearchToggle = () => {
    if (searchOpen) {
      setSearchInput('');
      setDebouncedSearch('');
    }
    setSearchOpen((open) => !open);
  };

  return (
    <Box
      component="aside"
      className={`app-sidebar ${collapsed ? 'app-sidebar--collapsed' : ''}`}
    >
      <Box className="app-sidebar__brand">
        {collapsed ? (
          <Tooltip title="Expand sidebar">
            <IconButton
              onClick={() => setCollapsed(false)}
              className="app-sidebar__collapsed-toggle"
              aria-label="Expand sidebar"
            >
              <ChevronRightRoundedIcon />
            </IconButton>
          </Tooltip>
        ) : (
          <>
            <Box className="app-sidebar__brand-icon">
              <AutoAwesomeOutlinedIcon />
            </Box>

            <Box className="app-sidebar__brand-info">
              <Typography className="app-sidebar__brand-name">
                DocSpace
              </Typography>
              <Typography className="app-sidebar__brand-subtitle">
                AI Document Workspace
              </Typography>
            </Box>

            <Tooltip title="Collapse sidebar">
              <IconButton
                size="small"
                onClick={() => setCollapsed(true)}
                className="app-sidebar__collapse"
                aria-label="Collapse sidebar"
              >
                <ChevronLeftRoundedIcon />
              </IconButton>
            </Tooltip>
          </>
        )}
      </Box>

      <Box className="app-sidebar__new-chat">
        <Tooltip title={collapsed ? 'New chat' : ''} placement="right">
          <Button
            variant="contained"
            startIcon={!collapsed && <AddRoundedIcon />}
            onClick={handleNewChat}
            fullWidth
          >
            {collapsed ? <AddRoundedIcon /> : 'New chat'}
          </Button>
        </Tooltip>
      </Box>

      <Box className="app-sidebar__navigation">
        {!collapsed && (
          <Typography className="app-sidebar__section-label">
            WORKSPACE
          </Typography>
        )}

        <List disablePadding>
          {navigationItems.map((item) => {
            const Icon = item.icon;

            return (
              <Tooltip
                key={item.path}
                title={collapsed ? item.label : ''}
                placement="right"
              >
                <ListItemButton
                  selected={location.pathname === item.path}
                  onClick={() => navigate(item.path)}
                  className="app-sidebar__nav-item"
                >
                  <ListItemIcon>
                    <Icon />
                  </ListItemIcon>
                  {!collapsed && <ListItemText primary={item.label} />}
                </ListItemButton>
              </Tooltip>
            );
          })}
        </List>
      </Box>

      <Divider className="app-sidebar__divider" />

      <Box className="app-sidebar__conversations">
        <Box className="app-sidebar__conversation-header">
          {!collapsed && (
            <Typography className="app-sidebar__section-label">
              CONVERSATIONS
            </Typography>
          )}

          <Tooltip title="Search conversations">
            <IconButton
              size="small"
              aria-label={
                searchOpen
                  ? 'Close conversation search'
                  : 'Search conversations'
              }
              onClick={handleSearchToggle}
            >
              {searchOpen ? (
                <CloseRoundedIcon fontSize="small" />
              ) : (
                <SearchRoundedIcon fontSize="small" />
              )}
            </IconButton>
          </Tooltip>
        </Box>

        {!collapsed && (
          <Box className="app-sidebar__conversation-scroll">
            {searchOpen && (
              <TextField
                fullWidth
                size="small"
                autoFocus
                placeholder="Search conversations..."
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                sx={{ mb: 1, px: 1 }}
                slotProps={{
                  input: {
                    endAdornment: searchInput ? (
                      <IconButton
                        size="small"
                        aria-label="Clear search"
                        onClick={() => {
                          setSearchInput('');
                          setDebouncedSearch('');
                        }}
                      >
                        <CloseRoundedIcon fontSize="small" />
                      </IconButton>
                    ) : null,
                  },
                }}
              />
            )}

            {isError && (
              <Box sx={{ px: 1, mb: 1 }}>
                <ApiErrorAlert error={error} onRetry={refetch} compact />
              </Box>
            )}

            {(isLoading || isFetching) && visibleConversations.length === 0 && (
              <Box
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 1,
                  px: 1.5,
                  py: 2,
                }}
              >
                <CircularProgress size={14} />
                <Typography variant="caption" color="text.secondary">
                  {debouncedSearch ? 'Searching…' : 'Loading conversations…'}
                </Typography>
              </Box>
            )}

            {!isLoading && !isError && visibleConversations.length === 0 && (
              <Typography
                variant="caption"
                color="text.secondary"
                sx={{ display: 'block', px: 1.5, py: 2 }}
              >
                {debouncedSearch
                  ? 'No matching conversations.'
                  : 'Your conversations will appear here.'}
              </Typography>
            )}

            {visibleConversations.map((conversation) => (
              <ListItemButton
                key={conversation.id}
                selected={activeConversationId === conversation.id}
                onClick={() => handleConversationClick(conversation.id)}
                className="app-sidebar__conversation-item"
              >
                <ListItemIcon>
                  <ChatBubbleOutlineRoundedIcon />
                </ListItemIcon>

                <ListItemText
                  primary={conversation.title}
                  slotProps={{ primary: { noWrap: true } }}
                />

                <Tooltip title="Conversation actions">
                  <IconButton
                    size="small"
                    aria-label={`Actions for ${conversation.title}`}
                    onClick={(event) => handleMenuOpen(event, conversation)}
                  >
                    <MoreHorizRoundedIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </ListItemButton>
            ))}
          </Box>
        )}

        {collapsed && (
          <Tooltip title="Conversation history" placement="right">
            <IconButton
              aria-label="Conversation history"
              onClick={() => setCollapsed((current) => !current)}
              className="app-sidebar__history-toggle"
            >
              <ChatBubbleOutlineRoundedIcon />
            </IconButton>
          </Tooltip>
        )}
      </Box>

      <Box className="app-sidebar__bottom">
        <Divider className="app-sidebar__divider" />

        <Tooltip title={collapsed ? 'Settings' : ''} placement="right">
          <ListItemButton
            selected={location.pathname === ROUTES.SETTINGS}
            onClick={() => navigate(ROUTES.SETTINGS)}
            className="app-sidebar__nav-item"
          >
            <ListItemIcon>
              <SettingsOutlinedIcon />
            </ListItemIcon>
            {!collapsed && <ListItemText primary="Settings" />}
          </ListItemButton>
        </Tooltip>

        <Divider className="app-sidebar__divider" />

        <Box className="app-sidebar__profile">
          <Tooltip
            title={
              collapsed ? `${accountName} · ${accountEmail}` : 'Account options'
            }
            placement="right"
          >
            <IconButton
              aria-label="Open account menu"
              aria-haspopup="menu"
              aria-expanded={Boolean(profileMenuAnchor)}
              className="app-sidebar__avatar-button"
              onClick={handleProfileMenuOpen}
            >
              <Avatar
                className="app-sidebar__avatar"
                src={currentUser?.avatar}
                alt={accountName}
              >
                {getUserInitials(currentUser?.name, currentUser?.email)}
              </Avatar>
            </IconButton>
          </Tooltip>
          {!collapsed && (
            <Box className="app-sidebar__profile-info">
              <Typography
                className="app-sidebar__profile-name"
                noWrap
                title={accountName}
              >
                {accountName}
              </Typography>
              <Typography
                className="app-sidebar__profile-email"
                noWrap
                title={accountEmail}
              >
                {accountEmail}
              </Typography>
            </Box>
          )}
        </Box>
      </Box>

      <Menu
        anchorEl={menuAnchor}
        open={Boolean(menuAnchor)}
        onClose={() => setMenuAnchor(null)}
      >
        <MenuItem onClick={() => openActionDialog('rename')}>
          <ListItemIcon>
            <EditOutlinedIcon fontSize="small" />
          </ListItemIcon>
          Rename
        </MenuItem>
        <MenuItem onClick={() => openActionDialog('delete')}>
          <ListItemIcon>
            <DeleteOutlineRoundedIcon fontSize="small" />
          </ListItemIcon>
          Delete
        </MenuItem>
      </Menu>

      <Menu
        id="account-menu"
        anchorEl={profileMenuAnchor}
        open={Boolean(profileMenuAnchor)}
        onClose={() => setProfileMenuAnchor(null)}
        anchorOrigin={{ vertical: 'top', horizontal: 'right' }}
        transformOrigin={{ vertical: 'bottom', horizontal: 'left' }}
      >
        <Box sx={{ px: 2, py: 1, maxWidth: 260 }}>
          <Typography variant="body2" sx={{ fontWeight: 600 }} noWrap>
            {accountName}
          </Typography>
          <Typography variant="caption" color="text.secondary" noWrap>
            {accountEmail}
          </Typography>
        </Box>
        <Divider />
        <MenuItem onClick={handleLogout} disabled={isLoggingOut}>
          <ListItemIcon>
            {isLoggingOut ? (
              <CircularProgress size={18} />
            ) : (
              <LogoutRoundedIcon fontSize="small" />
            )}
          </ListItemIcon>
          {isLoggingOut ? 'Signing out…' : 'Log out'}
        </MenuItem>
        {logoutError && (
          <Box sx={{ px: 1.5, py: 1, maxWidth: 300 }}>
            <Alert severity="error">{logoutError}</Alert>
          </Box>
        )}
      </Menu>

      <Dialog
        open={dialogMode === 'rename'}
        onClose={closeActionDialog}
        maxWidth="xs"
        fullWidth
      >
        <Box component="form" onSubmit={handleRename}>
          <DialogTitle>Rename conversation</DialogTitle>
          <DialogContent>
            {actionError && (
              <Alert severity="error" sx={{ mt: 1, mb: 2 }}>
                {actionError}
              </Alert>
            )}
            <TextField
              autoFocus
              fullWidth
              label="Conversation title"
              value={renameTitle}
              onChange={(event) => setRenameTitle(event.target.value)}
              slotProps={{
                htmlInput: {
                  maxLength: 160,
                },
              }}
              sx={{ mt: 1 }}
              disabled={updateState.isLoading}
            />
          </DialogContent>
          <DialogActions>
            <Button
              onClick={closeActionDialog}
              disabled={updateState.isLoading}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              disabled={updateState.isLoading || !renameTitle.trim()}
            >
              {updateState.isLoading ? 'Saving…' : 'Save'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>

      <Dialog
        open={dialogMode === 'delete'}
        onClose={closeActionDialog}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>Delete conversation?</DialogTitle>
        <DialogContent>
          {actionError && (
            <Alert severity="error" sx={{ mt: 1, mb: 2 }}>
              {actionError}
            </Alert>
          )}
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            This will permanently delete
            {selectedConversation
              ? ` “${selectedConversation.title}”`
              : ' this conversation'}
            . This action cannot be undone.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={closeActionDialog} disabled={deleteState.isLoading}>
            Cancel
          </Button>
          <Button
            color="error"
            variant="contained"
            onClick={handleDelete}
            disabled={deleteState.isLoading || !selectedConversation}
          >
            {deleteState.isLoading ? 'Deleting…' : 'Delete'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

export default Sidebar;
