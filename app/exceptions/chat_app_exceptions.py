class AppException(Exception):
    status_code = 500
    detail = "Application error"

    def __init__(self, detail: str | None = None):
        if detail:
            self.detail = detail
        super().__init__(self.detail)


class UserAlreadyExists(AppException):
    status_code = 409
    detail = "User already exists"


class UserNotFound(AppException):
    status_code = 404
    detail = "User not found"


class ConversationNotFound(AppException):
    status_code = 404
    detail = "Conversation not found"


class ChatNotFound(AppException):
    status_code = 404
    detail = "Chat not found"


class MessageNotFound(AppException):
    status_code = 404
    detail = "Message not found"


class MessageCreateFailed(AppException):
    status_code = 400
    detail = "Message creation failed"


class MessageUpdateFailed(AppException):
    status_code = 400
    detail = "Message update failed"


class MessageDeleteFailed(AppException):
    status_code = 400
    detail = "Message deletion failed"


class ProviderConfigurationRequired(AppException):
    status_code = 409
    detail = (
        "Configure your Azure OpenAI credentials with PUT /user/provider "
        "before starting an AI chat."
    )


class NotImplementedAppException(AppException):
    status_code = 501
    detail = "This feature is not implemented yet"


# Authentication exceptions
class AuthenticationError(AppException):
    status_code = 401
    detail = "Authentication failed"


class InvalidOAuthState(AuthenticationError):
    status_code = 401
    detail = "Invalid OAuth state"


class MissingAuthenticationCode(AuthenticationError):
    status_code = 401
    detail = "Authorization code is missing"


class GoogleTokenError(AuthenticationError):
    status_code = 401
    detail = "Failed to retrieve Google access token"


class GoogleUserInfoError(AuthenticationError):
    status_code = 401
    detail = "Failed to retrieve user information from Google"


class DocumentNotFound(AppException):
    status_code = 404
    detail = "Document not found"


class DocumentFileNotFound(AppException):
    status_code = 404
    detail = "Document file not found"


class ArtifactNotFound(AppException):
    status_code = 404
    detail = "Artifact not found"


class ArtifactFileNotFound(AppException):
    status_code = 404
    detail = "Artifact file not found"


class ArtifactEmpty(AppException):
    status_code = 400
    detail = "Artifact file is empty"


class ArtifactUnsupported(AppException):
    status_code = 415
    detail = "Generated artifact file type is not supported"


class ArtifactTooLarge(AppException):
    status_code = 413
    detail = "Generated artifacts cannot exceed 20 MB"


class TemplateNotFound(AppException):
    status_code = 404
    detail = "Template not found"


class DocumentArchived(AppException):
    status_code = 409
    detail = "Document is archived"


class DocumentDuplicate(AppException):
    status_code = 409
    detail = "Document already exists"


class DocumentEmpty(AppException):
    status_code = 400
    detail = "Uploaded file is empty"


class DocumentNameInvalid(AppException):
    status_code = 400
    detail = "Document name cannot be empty"


class DocumentUnsupported(AppException):
    status_code = 415
    detail = "Uploaded file type is not supported"
