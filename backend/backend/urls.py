from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView

from ai_agent_app.views import AskView, HistoryView
from backend.views import health, serve_media
from professional_portfolio_app.views import SiteColorsView
from visitors_app.views import ChallengeView, VerifyView, VisitView, robots, trap

urlpatterns = [
    path('admin/', admin.site.urls),
    path('get_presentation/', include('professional_portfolio_app.app_urls')),
    path('get_experience/', include('professional_portfolio_app.app_urls')),
    path('get_education/', include('professional_portfolio_app.app_urls')),  
    path('get_projects/', include('professional_portfolio_app.app_urls')),  
    path('get_social-links/', include('professional_portfolio_app.app_urls')),
    path('get_colors/', SiteColorsView.as_view()),
    path('', RedirectView.as_view(url=settings.FRONTEND_URL, permanent=False)),
    path('health/', health),
    path('captcha/challenge/', ChallengeView.as_view()),
    path('captcha/verify/', VerifyView.as_view()),
    path('agent/ask/', AskView.as_view()),
    path('agent/history/', HistoryView.as_view()),
    path('visits/', VisitView.as_view()),
    path('trap/', trap),
    path('robots.txt', robots),
    re_path(r'^media/(?P<path>.*)$', serve_media),
]
