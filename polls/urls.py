"""
URL configuration for polls project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import redirect

@csrf_exempt
def api_health_check(request):
    """Simple health check endpoint"""
    return JsonResponse({
        'status': 'ok',
        'message': 'Survey API is running'
    })

@csrf_exempt
def debug_contributors(request):
    """Debug endpoint to check contributors and device info"""
    from contributor.models import Contributor
    contributors = []
    for c in Contributor.objects.all().order_by('-created_at')[:5]:  # Last 5 contributors
        contributors.append({
            'phone': c.phone_number,
            'device_name': c.device_info.name,
            'device_type': c.device_info.device_type,
            'os_name': c.device_info.os_name,
            'browser_name': c.device_info.browser_name,
            'created_at': c.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    return JsonResponse({'contributors': contributors})

def home_redirect(request):
    """Redirect to reports dashboard"""
    return redirect('reports/')

urlpatterns = [
    path('', home_redirect, name='home'),
    path('admin/', admin.site.urls),
    path('api/', include('survey.api_urls')),
    path('api/health/', api_health_check, name='api_health'),
    path('api/debug/contributors/', debug_contributors, name='debug_contributors'),
    path('reports/', include('survey.reports_urls')),
]
