

from django.urls import path
from . import views

urlpatterns = [

    # Homepage
    path('', views.home, name='home'),

    # Login and Registration
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Delete URL
    path('delete/<str:code>/', views.delete_url, name='delete_url'),

    # Short URL Redirect
    path('<str:code>/', views.redirect_url, name='redirect_url'),

]

