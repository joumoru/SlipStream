"""
Email notification sender
Supports SendGrid and Resend
"""

import os
from typing import Dict, List, Optional
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content

class EmailSender:
    """Email notification sender"""
    
    def __init__(self):
        self.provider = self._detect_provider()
        
        if self.provider == 'sendgrid':
            api_key = os.getenv('SENDGRID_API_KEY')
            if not api_key:
                raise ValueError("SENDGRID_API_KEY must be set")
            self.client = SendGridAPIClient(api_key)
        elif self.provider == 'resend':
            # Resend setup (simpler API)
            self.api_key = os.getenv('RESEND_API_KEY')
            if not self.api_key:
                raise ValueError("RESEND_API_KEY must be set")
        else:
            raise ValueError("No email provider configured")
        
        self.from_email = os.getenv('EMAIL_FROM_ADDRESS', 'noreply@slipstream.app')
        self.from_name = os.getenv('EMAIL_FROM_NAME', 'SlipStream')
    
    def _detect_provider(self) -> str:
        """Detect which email provider is configured"""
        if os.getenv('SENDGRID_API_KEY'):
            return 'sendgrid'
        elif os.getenv('RESEND_API_KEY'):
            return 'resend'
        return None
    
    def send_email_sendgrid(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> bool:
        """Send email via SendGrid"""
        try:
            message = Mail(
                from_email=Email(self.from_email, self.from_name),
                to_emails=To(to_email),
                subject=subject,
                html_content=Content("text/html", html_content)
            )
            
            if text_content:
                message.add_content(Content("text/plain", text_content))
            
            response = self.client.send(message)
            
            if response.status_code >= 200 and response.status_code < 300:
                print(f"Email sent successfully to {to_email}")
                return True
            else:
                print(f"Email send failed: {response.status_code}")
                return False
        
        except Exception as e:
            print(f"SendGrid error: {e}")
            return False
    
    def send_email_resend(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> bool:
        """Send email via Resend"""
        import requests
        
        try:
            url = "https://api.resend.com/emails"
            
            payload = {
                "from": f"{self.from_name} <{self.from_email}>",
                "to": [to_email],
                "subject": subject,
                "html": html_content
            }
            
            if text_content:
                payload["text"] = text_content
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(url, json=payload, headers=headers)
            
            if response.status_code >= 200 and response.status_code < 300:
                print(f"Email sent successfully to {to_email}")
                return True
            else:
                print(f"Email send failed: {response.status_code} - {response.text}")
                return False
        
        except Exception as e:
            print(f"Resend error: {e}")
            return False
    
    def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> bool:
        """
        Send email (provider-agnostic)
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            html_content: HTML body
            text_content: Plain text body (optional)
        
        Returns:
            True if sent successfully
        """
        if self.provider == 'sendgrid':
            return self.send_email_sendgrid(to_email, subject, html_content, text_content)
        elif self.provider == 'resend':
            return self.send_email_resend(to_email, subject, html_content, text_content)
        else:
            print("No email provider configured")
            return False
    
    def render_template(self, template: str, variables: Dict) -> str:
        """
        Simple template rendering (replace {variable} with value)
        
        Args:
            template: Template string with {variable} placeholders
            variables: Dict of variable values
        
        Returns:
            Rendered string
        """
        result = template
        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            result = result.replace(placeholder, str(value))
        return result
    
    def send_notification(
        self,
        to_email: str,
        notification_type: str,
        variables: Dict,
        templates: Dict
    ) -> bool:
        """
        Send a notification using recipe templates
        
        Args:
            to_email: Recipient email
            notification_type: Type of notification (e.g., 'daily_hold', 'daily_exit')
            variables: Variables to fill in template
            templates: Notification templates from recipe
        
        Returns:
            True if sent successfully
        """
        if notification_type not in templates:
            print(f"Template not found: {notification_type}")
            return False
        
        template = templates[notification_type]
        
        # Render subject and body
        subject = self.render_template(template.get('subject', 'SlipStream Notification'), variables)
        body_template = template.get('body', '')
        
        # Convert markdown-style to HTML (simple version)
        html_body = self._markdown_to_html(self.render_template(body_template, variables))
        text_body = self.render_template(body_template, variables)
        
        return self.send_email(to_email, subject, html_body, text_body)
    
    def _markdown_to_html(self, text: str) -> str:
        """
        Simple markdown to HTML conversion
        (Just handles bold and line breaks for now)
        """
        # Convert **bold** to <strong>
        import re
        text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
        
        # Convert line breaks
        text = text.replace('\\n', '<br>')
        
        # Wrap in basic HTML
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                {text}
            </div>
        </body>
        </html>
        """
        
        return html


# Singleton instance
_sender = None

def get_email_sender() -> EmailSender:
    """Get or create email sender instance"""
    global _sender
    if _sender is None:
        _sender = EmailSender()
    return _sender
