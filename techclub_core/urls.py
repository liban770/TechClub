from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from accounts import views as account_views

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('', include('dashboard.urls')),
    path('', include('accounts.urls')),
    # Backwards-compatible /accounts/* aliases without duplicating named URL patterns
    path('accounts/login/', account_views.login_view),
    path('accounts/logout/', account_views.logout_view),
    path('accounts/activate/<str:token>/', account_views.activate_account_view),
    path('accounts/forgot-password/', account_views.forgot_password_view),
    path('accounts/verify-otp/', account_views.verify_otp_view),
    path('accounts/resend-otp/', account_views.resend_otp_view),
    path('', include('applications.urls')),
    path('', include('members.urls')),
    path('', include('events.urls')),
    path('', include('meetings.urls')),
    path('', include('announcements.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'static')
else:
    urlpatterns += [
        re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.BASE_DIR / 'static'}),
    ]
    if getattr(settings, 'SERVE_MEDIA_FILES', True):
        urlpatterns += [
            re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
        ]
