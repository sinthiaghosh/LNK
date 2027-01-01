
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.urls import reverse
from django.db import IntegrityError, transaction
from django.db.models import F, Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.timezone import make_aware, is_naive
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import RegistrationForm
from .models import URL

import uuid


# ==========================================
# HOMEPAGE - CREATE SHORT URL
# ==========================================

def home(request):

    short_url = None
    error = None

    if request.method == 'POST':

        original_url = request.POST.get(
            'original_url', ''
        ).strip()

        expiry_input = request.POST.get(
            'expires_at', ''
        ).strip()

        try:

            # Accept only HTTP and HTTPS URLs
            validator = URLValidator(
                schemes=['http', 'https']
            )

            validator(original_url)

            # Process expiry date
            expires_at = None

            if expiry_input:

                expires_at = parse_datetime(expiry_input)

                if expires_at is None:
                    raise ValueError("Invalid expiry date.")

                if is_naive(expires_at):
                    expires_at = make_aware(expires_at)

                if expires_at <= timezone.now():
                    raise ValueError(
                        "Expiry date must be in the future."
                    )

            # Separate guest URLs from registered-user URLs
            if request.user.is_authenticated:
                owner_filter = Q(user=request.user)
            else:
                owner_filter = Q(user__isnull=True)

            # Match the requested expiry as well as the URL.
            # This prevents reusing a URL with a different expiry.
            existing_urls = URL.objects.filter(
                original_url=original_url
            ).filter(
                owner_filter
            )

            if expires_at is None:

                existing_urls = existing_urls.filter(
                    expires_at__isnull=True
                )

            else:

                existing_urls = existing_urls.filter(
                    expires_at=expires_at
                )

            existing = existing_urls.first()

            if existing:

                code = existing.short_code

            else:

                # Generate a unique short code
                while True:

                    code = uuid.uuid4().hex[:6]

                    try:

                        # Use a transaction so a failed insert
                        # does not leave a broken transaction.
                        with transaction.atomic():

                            URL.objects.create(
                                user=(
                                    request.user
                                    if request.user.is_authenticated
                                    else None
                                ),
                                original_url=original_url,
                                short_code=code,
                                expires_at=expires_at
                            )

                        break

                    except IntegrityError:

                        # Retry only when the short code collided.
                        # Other database errors must not be hidden.
                        if URL.objects.filter(
                            short_code=code
                        ).exists():

                            continue

                        raise

            # Generate the complete shortened URL
            short_url = request.build_absolute_uri(
                reverse('redirect_url', args=[code])
            )

        except (ValidationError, ValueError):

            error = (
                "Please enter a valid HTTP/HTTPS URL "
                "and a future expiry date."
            )

    return render(
        request,
        'links/home.html',
        {
            'short_url': short_url,
            'error': error
        }
    )


# ==========================================
# ACTIVE URL FILTER
# ==========================================

def models_active_filter():

    return (
        Q(expires_at__isnull=True) |
        Q(expires_at__gt=timezone.now())
    )


# ==========================================
# SHORT URL REDIRECTION
# ==========================================

def redirect_url(request, code):

    url = get_object_or_404(
        URL,
        short_code=code
    )

    # Do not redirect expired URLs
    if url.is_expired:

        return HttpResponse(
            "This shortened URL has expired!",
            status=410
        )

    # Increase click count safely
    URL.objects.filter(
        pk=url.pk
    ).update(
        clicks=F('clicks') + 1
    )

    return redirect(url.original_url)


# ==========================================
# USER DASHBOARD
# ==========================================

@login_required
def dashboard(request):

    # Display only the logged-in user's URLs
    urls = URL.objects.filter(
        user=request.user
    ).order_by('-created_at')

    total_links = urls.count()

    active_links = urls.filter(
        models_active_filter()
    ).count()

    expired_links = total_links - active_links

    total_clicks = urls.aggregate(
        total=Sum('clicks')
    )['total'] or 0

    return render(
        request,
        'links/dashboard.html',
        {
            'urls': urls,
            'total_links': total_links,
            'active_links': active_links,
            'expired_links': expired_links,
            'total_clicks': total_clicks,
        }
    )


# ==========================================
# DELETE SHORT URL
# ==========================================

@login_required
@require_POST
def delete_url(request, code):

    # Only the owner can delete their short URL
    url = get_object_or_404(
        URL,
        short_code=code,
        user=request.user
    )

    url.delete()

    return redirect('dashboard')


# ==========================================
# USER REGISTRATION
# ==========================================

def register(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':

        form = RegistrationForm(request.POST)

        if form.is_valid():

            user = form.save()

            auth_login(request, user)

            return redirect('dashboard')

    else:

        form = RegistrationForm()

    return render(
        request,
        'links/register.html',
        {
            'form': form
        }
    )


# ==========================================
# USER LOGIN
# ==========================================

def user_login(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    error = None

    if request.method == 'POST':

        username = request.POST.get(
            'username', ''
        ).strip()

        password = request.POST.get(
            'password', ''
        )

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            auth_login(request, user)

            # Read the requested destination
            next_url = (
                request.POST.get('next') or
                request.GET.get('next')
            )

            # Allow only safe local redirects
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):

                return redirect(next_url)

            return redirect('dashboard')

        else:

            error = "Invalid username or password!"

    return render(
        request,
        'links/login.html',
        {
            'error': error
        }
    )


# ==========================================
# USER LOGOUT
# ==========================================

@require_POST
def user_logout(request):

    auth_logout(request)

    return redirect('home')
