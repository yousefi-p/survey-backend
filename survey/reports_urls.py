from django.urls import path
from . import reports_views

app_name = 'reports'

urlpatterns = [
    path('', reports_views.reports_dashboard, name='dashboard'),
    path('survey/<int:survey_id>/', reports_views.survey_report, name='survey_detail'),
    path('question/<int:question_id>/', reports_views.question_analysis, name='question_analysis'),
    path('export/<int:survey_id>/', reports_views.export_survey_data, name='export_data'),
]