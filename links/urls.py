from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [

    # Homepage
    path('', views.home, name='home'),

    # Login and Registration
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Password Reset
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='links/password_reset.html',
            email_template_name='links/password_reset_email.txt',
            subject_template_name='links/password_reset_subject.txt',
        ),
        name='password_reset'
    ),

    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='links/password_reset_done.html',
        ),
        name='password_reset_done'
    ),

    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='links/password_reset_confirm.html',
        ),
        name='password_reset_confirm'
    ),

    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='links/password_reset_complete.html',
        ),
        name='password_reset_complete'
    ),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Delete URL
    path('delete/<str:code>/', views.delete_url, name='delete_url'),

    # Short URL Redirect - Keep this last
    path('<str:code>/', views.redirect_url, name='redirect_url'),

]