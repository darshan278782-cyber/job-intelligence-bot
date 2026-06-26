"""
Email Alerts Service.

Provides asynchronous HTML email alerts and daily digests for candidates,
using aiosmtplib and Jinja2 templates. Gracefully falls back to logging
when SMTP is not configured.
"""

from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List
import aiosmtplib
from jinja2 import Template

from app.config.settings import settings
from app.models.job_match import JobMatch
from app.utils.logger import structlog

logger = structlog.get_logger(__name__)

# Premium, modern responsive HTML email template for daily digests
HTML_DIGEST_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Your Daily Job Matches Digest</title>
    <style>
        body {
            font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
            background-color: #f3f4f6;
            color: #1f2937;
            margin: 0;
            padding: 0;
        }
        .container {
            max-width: 600px;
            margin: 20px auto;
            background-color: #ffffff;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        }
        .header {
            background-color: #1e3a8a;
            color: #ffffff;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            margin: 0;
            font-size: 24px;
            font-weight: 700;
        }
        .header p {
            margin: 5px 0 0 0;
            font-size: 14px;
            color: #38bdf8;
        }
        .content {
            padding: 30px;
        }
        .greeting {
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 15px;
        }
        .intro {
            font-size: 14px;
            color: #4b5563;
            line-height: 1.5;
            margin-bottom: 25px;
        }
        .job-card {
            border: 1px solid #e5e7eb;
            border-radius: 6px;
            padding: 20px;
            margin-bottom: 15px;
            background-color: #f9fafb;
        }
        .job-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 10px;
        }
        .job-title {
            font-size: 16px;
            font-weight: 700;
            color: #1e3a8a;
            margin: 0;
        }
        .company-name {
            font-size: 13px;
            color: #4b5563;
            margin: 2px 0 0 0;
        }
        .badge {
            background-color: #10b981;
            color: #ffffff;
            font-size: 12px;
            font-weight: 700;
            padding: 4px 8px;
            border-radius: 9999px;
            display: inline-block;
        }
        .badge.strong { background-color: #3b82f6; }
        .badge.good { background-color: #f59e0b; }
        
        .job-details {
            font-size: 13px;
            color: #6b7280;
            margin-bottom: 15px;
        }
        .btn-apply {
            display: inline-block;
            background-color: #0d9488;
            color: #ffffff;
            font-size: 13px;
            font-weight: 600;
            padding: 8px 16px;
            text-decoration: none;
            border-radius: 4px;
        }
        .footer {
            background-color: #f9fafb;
            padding: 20px;
            text-align: center;
            font-size: 11px;
            color: #9ca3af;
            border-top: 1px solid #e5e7eb;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>AI Job Intelligence Bot</h1>
            <p>Your Daily Job Matching Digest</p>
        </div>
        <div class="content">
            <div class="greeting">Hello {{ candidate_name }},</div>
            <div class="intro">
                We found some exciting new job listings that are highly compatible with your professional profile, 
                skills, and preferences. Take a look at your top matches for today:
            </div>
            
            {% for m in matches %}
            <div class="job-card">
                <div class="job-header">
                    <div>
                        <h2 class="job-title">{{ m.job.title }}</h2>
                        <p class="company-name">{{ m.job.company }}</p>
                    </div>
                    <span class="badge {% if m.classification == 'excellent' %}excellent{% elif m.classification == 'strong' %}strong{% else %}good{% endif %}">
                        {{ m.total_score }}% Match
                    </span>
                </div>
                <div class="job-details">
                    📍 {{ m.job.location or 'Not specified' }} &bull; 💼 {{ (m.job.work_mode or 'onsite').title() }} &bull; 💰 {{ m.job.salary_display }}
                </div>
                <a href="{{ m.job.apply_url }}" class="btn-apply" target="_blank">View & Apply</a>
            </div>
            {% endfor %}
            
        </div>
        <div class="footer">
            You are receiving this because you enabled daily job alerts.<br>
            © 2026 AI Job Intelligence Bot. All rights reserved.
        </div>
    </div>
</body>
</html>
"""


class EmailAlertsService:
    """Sends async job digests and alerts using aiosmtplib and Jinja2."""

    def __init__(self):
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.username = settings.smtp_user
        self.password = settings.smtp_password
        self.from_email = settings.smtp_from_email or self.username
        self.from_name = settings.smtp_from_name
        
        self.is_configured = bool(self.host and self.username and self.password)
        if self.is_configured:
            logger.info("SMTP service configured successfully", host=self.host, port=self.port)
        else:
            logger.warning("SMTP credentials not set. Daily digests will be logged in files instead of sent.")

    async def send_daily_digest(self, email: str, name: str, new_matches: List[JobMatch]) -> bool:
        """
        Send a daily HTML digest email of new matches.
        Falls back to local file logging if SMTP is not configured.
        """
        if not new_matches:
            logger.info("No new matches to send for digest, skipping", email=email)
            return False

        logger.info("Preparing daily digest email", email=email, match_count=len(new_matches))

        # Render HTML template
        template = Template(HTML_DIGEST_TEMPLATE)
        html_content = template.render(
            candidate_name=name,
            matches=new_matches
        )

        # Fallback if SMTP is not configured: save to a local HTML file for developers to inspect!
        # This is an extremely useful self-healing and inspection pattern!
        if not self.is_configured:
            fallback_dir = settings.export_path / "logged_emails"
            fallback_dir.mkdir(parents=True, exist_ok=True)
            file_path = fallback_dir / f"digest_{email}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.html"
            
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(html_content)
                logger.info("SMTP not configured. Saved rendered email digest to file", path=str(file_path))
                return True
            except Exception as e:
                logger.error("Failed to write fallback email digest file", error=str(e))
                return False

        # Send real email
        message = MIMEMultipart("alternative")
        message["From"] = f"{self.from_name} <{self.from_email}>"
        message["To"] = email
        message["Subject"] = f"Your Daily Job Matches Digest — {len(new_matches)} New Opportunities!"

        # Attach HTML
        message.attach(MIMEText(html_content, "html"))

        try:
            kwargs = {
                "hostname": self.host,
                "port": self.port,
                "use_tls": settings.smtp_use_tls
            }
            
            # Connect and send
            async with aiosmtplib.SMTP(**kwargs) as smtp:
                await smtp.login(self.username, self.password)
                await smtp.send_message(message)
                
            logger.info("Successfully sent daily digest email via SMTP", email=email)
            return True
        except Exception as e:
            logger.error("Failed to send daily digest email via SMTP", email=email, error=str(e))
            return False


# Global singleton instance
_email_service = None

def get_email_service() -> EmailAlertsService:
    """Get or create the global EmailAlertsService singleton."""
    global _email_service
    if _email_service is None:
        _email_service = EmailAlertsService()
    return _email_service
