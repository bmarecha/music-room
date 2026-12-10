import asyncio
import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import quote

from app.core.config import settings

logger = logging.getLogger("musicroom.email")


class EmailDeliveryError(Exception):
    """Raised when sending an email via SMTP fails."""


def is_email_configured() -> bool:
    """Return True when real SMTP email delivery is enabled and configured."""
    return settings.email_enabled and bool(
        settings.email_host and settings.email_user and settings.email_pass
    )


def _send_smtp_sync(message: EmailMessage) -> None:
    context = ssl.create_default_context()
    if settings.email_secure:
        with smtplib.SMTP_SSL(
            settings.email_host,
            settings.email_port,
            timeout=10,
            context=context,
        ) as server:
            server.login(settings.email_user, settings.email_pass)
            server.send_message(message)
    else:
        with smtplib.SMTP(settings.email_host, settings.email_port, timeout=10) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(settings.email_user, settings.email_pass)
            server.send_message(message)


async def send_email(
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
) -> bool:
    """Send an email via SMTP, or log a mock dispatch when SMTP is not configured."""
    if not is_email_configured():
        logger.info("MOCK EMAIL DISPATCH to=%s subject=%r\n%s", to_email, subject, text_body)
        return False

    sender = settings.email_from or settings.email_user
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = to_email
    message.set_content(text_body)
    if html_body:
        message.add_alternative(html_body, subtype="html")

    try:
        await asyncio.to_thread(_send_smtp_sync, message)
    except (smtplib.SMTPException, OSError) as exc:
        logger.error("Failed to send email to %s: %s", to_email, exc)
        raise EmailDeliveryError("Failed to send email") from exc

    logger.info("Email sent to %s (%s)", to_email, subject)
    return True


def _frontend_action_url(path: str, token: str) -> str:
    base = settings.frontend_url.rstrip("/")
    return f"{base}/{path.lstrip('/')}?token={quote(token, safe='')}"


async def send_verification_email(to_email: str, token: str) -> bool:
    """Send an account email-verification message with link and copyable token."""
    verify_url = _frontend_action_url("/verify-email", token)
    escaped_url = html.escape(verify_url)
    escaped_token = html.escape(token)

    text_body = (
        "Welcome to Music Room!\n\n"
        "Verify your email address by opening this link:\n"
        f"{verify_url}\n\n"
        "Or paste this verification token into the app:\n"
        f"{token}\n"
    )
    html_body = (
        "<p>Welcome to <strong>Music Room</strong>!</p>"
        f'<p><a href="{escaped_url}">Verify my email address</a></p>'
        "<p>Or paste this verification token into the app:</p>"
        f"<pre>{escaped_token}</pre>"
    )
    return await send_email(
        to_email=to_email,
        subject="Music Room — Verify your email",
        text_body=text_body,
        html_body=html_body,
    )


async def send_password_reset_email(to_email: str, token: str) -> bool:
    """Send a password-reset message with link and copyable token."""
    reset_url = _frontend_action_url("/reset-password", token)
    escaped_url = html.escape(reset_url)
    escaped_token = html.escape(token)

    text_body = (
        "You requested a password reset for Music Room.\n\n"
        "Reset your password by opening this link:\n"
        f"{reset_url}\n\n"
        "Or paste this reset token into the app:\n"
        f"{token}\n"
    )
    html_body = (
        "<p>You requested a password reset for <strong>Music Room</strong>.</p>"
        f'<p><a href="{escaped_url}">Reset my password</a></p>'
        "<p>Or paste this reset token into the app:</p>"
        f"<pre>{escaped_token}</pre>"
    )
    return await send_email(
        to_email=to_email,
        subject="Music Room — Reset your password",
        text_body=text_body,
        html_body=html_body,
    )
