from django.http import JsonResponse
from django.urls import path

def health_check(request):
    return JsonResponse({"status": "healthy"})

# Add to laszershow/urls.py
from .views import health_check

urlpatterns = [
    # ... existing URLs
    path('health/', health_check, name='health_check'),
]