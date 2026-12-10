from pydantic import BaseModel, EmailStr, Field, model_validator

from app.schemas.user import UserRead


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    public_name: str = Field(min_length=1, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    is_email_validated: bool
    user: UserRead


class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=6, max_length=128)


class GoogleOAuthRequest(BaseModel):
    id_token: str | None = None
    code: str | None = None
    redirect_uri: str | None = None
    code_verifier: str | None = None

    @model_validator(mode="after")
    def validate_credentials(self) -> "GoogleOAuthRequest":
        if not self.id_token and not self.code:
            raise ValueError("Either id_token or code must be provided")
        if self.code and not self.redirect_uri:
            raise ValueError("redirect_uri is required when exchanging an authorization code")
        return self


class MessageResponse(BaseModel):
    message: str

