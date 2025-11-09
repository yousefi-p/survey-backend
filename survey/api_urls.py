from django.urls import path
from . import api_views

app_name = 'survey_api'

urlpatterns = [
    # Survey endpoints
    path('survey/active/', api_views.SurveyAPIView.as_view(), name='active_survey'),
    path('survey/<int:survey_id>/', api_views.SurveyAPIView.as_view(), name='survey_detail'),
    path('survey/<int:survey_id>/questions/', api_views.SurveyAPIView.as_view(), name='survey_questions'),
    
    # Response endpoints
    path('save-answer/', api_views.save_answer, name='save_answer'),
    path('submit-poll/', api_views.submit_survey, name='submit_survey'),
    path('check-completion/', api_views.check_completion, name='check_completion'),
    
    # OTP endpoints
    path('send-otp/', api_views.send_otp, name='send_otp'),
    path('verify-otp/', api_views.verify_otp, name='verify_otp'),
]