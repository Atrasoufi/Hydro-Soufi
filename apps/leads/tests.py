from unittest.mock import patch

from django.test import SimpleTestCase
from rest_framework.test import APIClient


class ContactRequestAPITests(SimpleTestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = "/leads/api/consultation/"
        self.valid_payload = {
            "name": "Test User",
            "phone": "09123456789",
            "email": "test@example.com",
            "subject": "Consultation",
            "message": "Please contact me.",
        }

    @patch("apps.leads.api.views.base_views.EmailMessage.send", return_value=1)
    def test_valid_request_sends_email(self, send_email):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["detail"], "Your message was sent successfully.")
        send_email.assert_called_once_with(fail_silently=False)

    @patch("apps.leads.api.views.base_views.EmailMessage.send", return_value=1)
    def test_invalid_request_returns_field_validation_errors(self, send_email):
        payload = {**self.valid_payload, "name": ""}

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data)
        send_email.assert_not_called()

    @patch(
        "apps.leads.api.views.base_views.EmailMessage.send",
        side_effect=Exception("SMTP down"),
    )
    def test_email_exception_returns_service_unavailable(self, send_email):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.data,
            {"detail": "Sending email failed, please try again."},
        )
        send_email.assert_called_once_with(fail_silently=False)
