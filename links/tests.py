
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone

from .models import URL


class URLShortenerTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="TestPassword123!"
        )

    # ======================================
    # HOMEPAGE TESTS
    # ======================================

    def test_homepage_loads(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)

    def test_guest_can_create_short_url(self):
        response = self.client.post(
            reverse("home"),
            {
                "original_url": "https://example.com"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["short_url"])

        self.assertTrue(
            URL.objects.filter(
                original_url="https://example.com",
                user__isnull=True
            ).exists()
        )

    def test_logged_in_user_can_create_short_url(self):
        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        response = self.client.post(
            reverse("home"),
            {
                "original_url": "https://example.com"
            }
        )

        self.assertEqual(response.status_code, 200)

        url = URL.objects.get(
            original_url="https://example.com",
            user=self.user
        )

        self.assertIsNotNone(url.short_code)

    def test_invalid_url_is_rejected(self):
        response = self.client.post(
            reverse("home"),
            {
                "original_url": "not-a-valid-url"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["error"])
        self.assertEqual(URL.objects.count(), 0)

    def test_non_http_url_is_rejected(self):
        response = self.client.post(
            reverse("home"),
            {
                "original_url": "ftp://example.com"
            }
        )

        self.assertIsNotNone(response.context["error"])
        self.assertEqual(URL.objects.count(), 0)

    def test_duplicate_guest_url_reuses_existing_code(self):
        first_response = self.client.post(
            reverse("home"),
            {
                "original_url": "https://example.com"
            }
        )

        first_url = URL.objects.get(
            original_url="https://example.com"
        )

        second_response = self.client.post(
            reverse("home"),
            {
                "original_url": "https://example.com"
            }
        )

        self.assertEqual(
            first_response.context["short_url"],
            second_response.context["short_url"]
        )

        self.assertEqual(URL.objects.count(), 1)

    def test_guest_and_user_urls_are_separate(self):
        self.client.post(
            reverse("home"),
            {
                "original_url": "https://example.com"
            }
        )

        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        self.client.post(
            reverse("home"),
            {
                "original_url": "https://example.com"
            }
        )

        self.assertEqual(
            URL.objects.filter(
                original_url="https://example.com"
            ).count(),
            2
        )

    def test_past_expiry_date_is_rejected(self):
        past_date = (
            timezone.now() - timedelta(days=1)
        ).strftime("%Y-%m-%dT%H:%M")

        response = self.client.post(
            reverse("home"),
            {
                "original_url": "https://example.com",
                "expires_at": past_date
            }
        )

        self.assertIsNotNone(response.context["error"])
        self.assertEqual(URL.objects.count(), 0)

    # ======================================
    # REDIRECTION TESTS
    # ======================================

    def test_short_url_redirects_correctly(self):
        url = URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="abc123"
        )

        response = self.client.get(
            reverse(
                "redirect_url",
                args=[url.short_code]
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url,
            "https://example.com"
        )

    def test_click_count_increases_after_redirect(self):
        url = URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="click1",
            clicks=0
        )

        self.client.get(
            reverse(
                "redirect_url",
                args=[url.short_code]
            )
        )

        url.refresh_from_db()

        self.assertEqual(url.clicks, 1)

    def test_multiple_clicks_are_counted(self):
        url = URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="click2",
            clicks=0
        )

        for _ in range(5):
            self.client.get(
                reverse(
                    "redirect_url",
                    args=[url.short_code]
                )
            )

        url.refresh_from_db()

        self.assertEqual(url.clicks, 5)

    def test_expired_url_returns_410(self):
        url = URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="expire1",
            expires_at=(
                timezone.now() - timedelta(days=1)
            )
        )

        response = self.client.get(
            reverse(
                "redirect_url",
                args=[url.short_code]
            )
        )

        self.assertEqual(response.status_code, 410)

        url.refresh_from_db()

        self.assertEqual(url.clicks, 0)

    def test_nonexistent_short_code_returns_404(self):
        response = self.client.get(
            reverse(
                "redirect_url",
                args=["missing"]
            )
        )

        self.assertEqual(response.status_code, 404)

    # ======================================
    # DASHBOARD TESTS
    # ======================================

    def test_dashboard_requires_login(self):
        response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(response.status_code, 302)

    def test_dashboard_shows_only_own_urls(self):
        another_user = User.objects.create_user(
            username="anotheruser",
            password="AnotherPassword123!"
        )

        URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="user001"
        )

        URL.objects.create(
            user=another_user,
            original_url="https://google.com",
            short_code="user002"
        )

        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(response.status_code, 200)

        urls = response.context["urls"]

        self.assertEqual(urls.count(), 1)
        self.assertEqual(urls.first().short_code, "user001")

    def test_dashboard_statistics(self):
        URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="stats01",
            clicks=5
        )

        URL.objects.create(
            user=self.user,
            original_url="https://google.com",
            short_code="stats02",
            clicks=3,
            expires_at=(
                timezone.now() - timedelta(days=1)
            )
        )

        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(response.context["total_links"], 2)
        self.assertEqual(response.context["active_links"], 1)
        self.assertEqual(response.context["expired_links"], 1)
        self.assertEqual(response.context["total_clicks"], 8)

    # ======================================
    # DELETE URL TESTS
    # ======================================

    def test_delete_url_requires_login(self):
        url = URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="delete1"
        )

        response = self.client.post(
            reverse(
                "delete_url",
                args=[url.short_code]
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            URL.objects.filter(pk=url.pk).exists()
        )

    def test_user_can_delete_own_url(self):
        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        url = URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="delete2"
        )

        response = self.client.post(
            reverse(
                "delete_url",
                args=[url.short_code]
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            URL.objects.filter(pk=url.pk).exists()
        )

    def test_user_cannot_delete_another_users_url(self):
        another_user = User.objects.create_user(
            username="anotheruser",
            password="AnotherPassword123!"
        )

        url = URL.objects.create(
            user=another_user,
            original_url="https://example.com",
            short_code="delete3"
        )

        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        response = self.client.post(
            reverse(
                "delete_url",
                args=[url.short_code]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            URL.objects.filter(pk=url.pk).exists()
        )

    def test_delete_url_rejects_get_request(self):
        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        url = URL.objects.create(
            user=self.user,
            original_url="https://example.com",
            short_code="delete4"
        )

        response = self.client.get(
            reverse(
                "delete_url",
                args=[url.short_code]
            )
        )

        self.assertEqual(response.status_code, 405)

        self.assertTrue(
            URL.objects.filter(pk=url.pk).exists()
        )

    # ======================================
    # REGISTRATION TESTS
    # ======================================

    def test_registration_page_loads(self):
        response = self.client.get("/register/")

        self.assertEqual(response.status_code, 200)

    def test_user_can_register(self):
        response = self.client.post(
            "/register/",
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": "NewStrongPassword123!",
                "password2": "NewStrongPassword123!"
            }
        )

        self.assertTrue(
            User.objects.filter(
                username="newuser"
            ).exists()
        )

        self.assertEqual(response.status_code, 302)

    def test_duplicate_email_registration_is_rejected(self):
        response = self.client.post(
            "/register/",
            {
                "username": "newuser",
                "email": "TEST@example.com",
                "password1": "NewStrongPassword123!",
                "password2": "NewStrongPassword123!"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            User.objects.filter(
                username="newuser"
            ).exists()
        )

    # ======================================
    # LOGIN TESTS
    # ======================================

    def test_login_with_correct_credentials(self):
        response = self.client.post(
            "/login/",
            {
                "username": "testuser",
                "password": "TestPassword123!"
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            response.wsgi_request.user.is_authenticated
        )

    def test_login_with_wrong_password(self):
        response = self.client.post(
            "/login/",
            {
                "username": "testuser",
                "password": "WrongPassword123!"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            response.wsgi_request.user.is_authenticated
        )

    # ======================================
    # LOGOUT TESTS
    # ======================================

    def test_logout_requires_post(self):
        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        response = self.client.get("/logout/")

        self.assertEqual(response.status_code, 405)

    def test_user_can_logout(self):
        self.client.login(
            username="testuser",
            password="TestPassword123!"
        )

        response = self.client.post("/logout/")

        self.assertEqual(response.status_code, 302)

        dashboard_response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(dashboard_response.status_code, 302)
