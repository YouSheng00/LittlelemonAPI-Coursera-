from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # Djoser auth: /api/users/, /api/users/me/
    path('api/', include('djoser.urls')),
    # Djoser authtoken: /token/login/, /token/logout/
    path('', include('djoser.urls.authtoken')),
    # Little Lemon API endpoints
    path('api/', include('LittleLemonAPI.urls')),
]
