from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.urls import reverse
from django.db import IntegrityError
from django.db.models import F, Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.timezone import make_aware, is_naive
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.forms import UserCreationForm

from django.core.validators import URLValidator
from django.core.exceptions import ValidationError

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

            URLValidator()(original_url)

            expires_at = None

            if expiry_input:

                expires_at = parse_datetime(expiry_input)

                if expires_at is None:
                    raise ValueError("Invalid expiry date.")

                if is_naive(expires_at):
                    expires_at = make_aware(expires_at)

                if expires_at <= timezone.now():
                    raise ValueError(
                        "Expiry must be in the future."
                    )

            # Keep guest URLs separate from registered users' URLs
            if request.user.is_authenticated:
                owner_filter = Q(user=request.user)
            else:
                owner_filter = Q(user__isnull=True)

            # Find existing active URL belonging to this user
            existing = URL.objects.filter(
                original_url=original_url
            ).filter(
                owner_filter
            ).filter(
                Q(expires_at__isnull=True) |
                Q(expires_at__gt=timezone.now())
            ).first()

            if existing:

                code = existing.short_code

            else:

                while True:

                    code = uuid.uuid4().hex[:6]

                    try:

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
                        continue

            short_url = request.build_absolute_uri(
                reverse('redirect_url', args=[code])
            )

        except (ValidationError, ValueError):

            error = (
                "Please enter a valid URL and expiry date."
            )

    return render(request, 'links/home.html', {
        'short_url': short_url,
        'error': error
    })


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

    # Expired URLs cannot be used
    if url.is_expired:

        return HttpResponse(
            "This shortened URL has expired!",
            status=410
        )

    # Increase click count without deleting the URL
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

    return render(request, 'links/dashboard.html', {

        'urls': urls,

        'total_links': total_links,

        'active_links': active_links,

        'expired_links': expired_links,

        'total_clicks': total_clicks,

    })


# ==========================================
# DELETE SHORT URL
# ==========================================

@login_required
@require_POST
def delete_url(request, code):

    # Find only a URL belonging to the logged-in user
    url = get_object_or_404(
        URL,
        short_code=code,
        user=request.user
    )

    # Permanently delete the database record
    url.delete()

    return redirect('dashboard')


# ==========================================
# USER REGISTRATION
# ==========================================

def register(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':

        form = UserCreationForm(request.POST)

        if form.is_valid():

            user = form.save()

            auth_login(request, user)

            return redirect('dashboard')

    else:

        form = UserCreationForm()

    return render(request, 'links/register.html', {
        'form': form
    })


# ==========================================
# USER LOGIN
# ==========================================

def user_login(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    error = None

    if request.method == 'POST':

        username = request.POST.get('username')

        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            auth_login(request, user)

            return redirect('dashboard')

        else:

            error = "Invalid username or password!"

    return render(request, 'links/login.html', {
        'error': error
    })


# ==========================================
# USER LOGOUT
# ==========================================

@require_POST
def user_logout(request):

    auth_logout(request)

    return redirect('home')