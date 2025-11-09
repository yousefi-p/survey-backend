from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
import json

from .models import (
    Survey, Question, UserResponse, SurveyResponse, QuestionOption
)
from contributor.models import Contributor


def reports_dashboard(request):
    """Main reports dashboard"""
    # Get basic statistics
    total_surveys = Survey.objects.filter(is_active=True).count()
    total_contributors = Contributor.objects.filter(is_phone_verified=True).count()
    total_responses = SurveyResponse.objects.filter(is_completed=True).count()
    total_questions_answered = UserResponse.objects.count()
    
    # Recent activity (last 7 days)
    week_ago = timezone.now() - timedelta(days=7)
    recent_responses = SurveyResponse.objects.filter(
        completed_at__gte=week_ago,
        is_completed=True
    ).count()
    
    # Get surveys with response counts
    surveys = Survey.objects.filter(is_active=True).annotate(
        response_count=Count('surveyresponse', filter=Q(surveyresponse__is_completed=True)),
        total_questions=Count('question', filter=Q(question__is_active=True))
    ).order_by('-created_at')
    
    context = {
        'total_surveys': total_surveys,
        'total_contributors': total_contributors,
        'total_responses': total_responses,
        'total_questions_answered': total_questions_answered,
        'recent_responses': recent_responses,
        'surveys': surveys,
    }
    
    return render(request, 'reports/dashboard.html', context)


def survey_report(request, survey_id):
    """Detailed report for a specific survey"""
    survey = get_object_or_404(Survey, id=survey_id, is_active=True)
    
    # Basic survey statistics
    total_started = SurveyResponse.objects.filter(survey=survey).count()
    total_completed = SurveyResponse.objects.filter(survey=survey, is_completed=True).count()
    completion_rate = (total_completed / total_started * 100) if total_started > 0 else 0
    
    # Get all questions with their statistics
    questions = Question.objects.filter(survey=survey, is_active=True).order_by('question_order')
    question_stats = []
    
    for question in questions:
        stats = {
            'question': question,
            'total_responses': UserResponse.objects.filter(question=question).count(),
            'response_rate': 0,
        }
        
        if total_completed > 0:
            stats['response_rate'] = (stats['total_responses'] / total_completed) * 100
        
        if question.question_type == 'score':
            # Calculate score statistics
            score_responses = UserResponse.objects.filter(
                question=question, 
                score_response__isnull=False
            )
            if score_responses.exists():
                avg_score = score_responses.aggregate(Avg('score_response'))['score_response__avg']
                stats['average_score'] = round(avg_score, 2) if avg_score else 0
                
                # Score distribution
                stats['score_distribution'] = {}
                for i in range(1, 11):
                    count = score_responses.filter(score_response=i).count()
                    stats['score_distribution'][i] = count
        
        elif question.question_type in ['single_choice', 'multiple_choice']:
            # Option statistics
            option_stats = []
            options = question.options.filter(is_active=True)
            
            for option in options:
                if question.question_type == 'single_choice':
                    count = UserResponse.objects.filter(
                        question=question, 
                        selected_option=option
                    ).count()
                else:  # multiple_choice
                    count = UserResponse.objects.filter(
                        question=question,
                        selected_options=option
                    ).count()
                
                percentage = (count / stats['total_responses'] * 100) if stats['total_responses'] > 0 else 0
                option_stats.append({
                    'option': option,
                    'count': count,
                    'percentage': round(percentage, 1)
                })
            
            stats['option_stats'] = option_stats
        
        elif question.question_type == 'text':
            # Get sample text responses
            text_responses = UserResponse.objects.filter(
                question=question,
                text_response__isnull=False
            ).exclude(text_response='').order_by('-created_at')[:10]
            
            stats['sample_responses'] = [r.text_response for r in text_responses]
        
        question_stats.append(stats)
    
    # Response timeline (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    daily_responses = []
    
    for i in range(30):
        date = (timezone.now() - timedelta(days=29-i)).date()
        count = SurveyResponse.objects.filter(
            survey=survey,
            completed_at__date=date,
            is_completed=True
        ).count()
        daily_responses.append({
            'date': date.strftime('%Y-%m-%d'),
            'count': count
        })
    
    context = {
        'survey': survey,
        'total_started': total_started,
        'total_completed': total_completed,
        'completion_rate': round(completion_rate, 1),
        'question_stats': question_stats,
        'daily_responses': json.dumps(daily_responses),
    }
    
    return render(request, 'reports/survey_detail.html', context)


def question_analysis(request, question_id):
    """Detailed analysis for a specific question"""
    question = get_object_or_404(Question, id=question_id, is_active=True)
    
    # Basic statistics
    total_responses = UserResponse.objects.filter(question=question).count()
    
    context = {
        'question': question,
        'total_responses': total_responses,
    }
    
    if question.question_type == 'score':
        # Detailed score analysis
        score_responses = UserResponse.objects.filter(
            question=question,
            score_response__isnull=False
        ).values('score_response').annotate(count=Count('id')).order_by('score_response')
        
        scores_data = {str(i): 0 for i in range(1, 11)}
        for item in score_responses:
            scores_data[str(item['score_response'])] = item['count']
        
        avg_score = UserResponse.objects.filter(
            question=question, 
            score_response__isnull=False
        ).aggregate(Avg('score_response'))['score_response__avg']
        
        context.update({
            'scores_data': json.dumps(scores_data),
            'average_score': round(avg_score, 2) if avg_score else 0,
        })
    
    elif question.question_type in ['single_choice', 'multiple_choice']:
        # Detailed option analysis
        options_data = {}
        colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40']
        
        options = question.options.filter(is_active=True)
        for i, option in enumerate(options):
            if question.question_type == 'single_choice':
                count = UserResponse.objects.filter(
                    question=question,
                    selected_option=option
                ).count()
            else:
                count = UserResponse.objects.filter(
                    question=question,
                    selected_options=option
                ).count()
            
            options_data[option.option_text] = {
                'count': count,
                'color': colors[i % len(colors)]
            }
        
        context.update({
            'options_data': json.dumps(options_data),
        })
    
    elif question.question_type == 'text':
        # Text responses with analysis
        text_responses = UserResponse.objects.filter(
            question=question,
            text_response__isnull=False
        ).exclude(text_response='').order_by('-created_at')
        
        # Simple word frequency analysis
        all_text = ' '.join([r.text_response for r in text_responses])
        words = all_text.split()
        word_freq = {}
        for word in words:
            word = word.strip('.,!?؛،')
            if len(word) > 2:  # Filter out short words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Get top 20 words
        top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:20]
        
        context.update({
            'text_responses': text_responses[:50],  # Show first 50 responses
            'total_text_responses': text_responses.count(),
            'top_words': top_words,
        })
    
    return render(request, 'reports/question_analysis.html', context)


def export_survey_data(request, survey_id):
    """Export survey data as JSON"""
    survey = get_object_or_404(Survey, id=survey_id, is_active=True)
    
    # Get all responses for this survey
    survey_responses = SurveyResponse.objects.filter(
        survey=survey,
        is_completed=True
    ).select_related('contributor')
    
    export_data = {
        'survey': {
            'id': survey.id,
            'title': survey.title,
            'description': survey.description,
            'created_at': survey.created_at.isoformat(),
        },
        'responses': []
    }
    
    for survey_response in survey_responses:
        contributor_responses = UserResponse.objects.filter(
            contributor=survey_response.contributor,
            question__survey=survey
        ).select_related('question', 'selected_option').prefetch_related('selected_options')
        
        response_data = {
            'contributor_phone': survey_response.contributor.phone_number,
            'completed_at': survey_response.completed_at.isoformat() if survey_response.completed_at else None,
            'answers': {}
        }
        
        for user_response in contributor_responses:
            question_id = str(user_response.question.id)
            question_text = user_response.question.question_text
            
            if user_response.question.question_type == 'text':
                answer = user_response.text_response
            elif user_response.question.question_type == 'score':
                answer = user_response.score_response
            elif user_response.question.question_type == 'single_choice':
                answer = user_response.selected_option.option_text if user_response.selected_option else None
            elif user_response.question.question_type == 'multiple_choice':
                answer = [opt.option_text for opt in user_response.selected_options.all()]
            else:
                answer = None
            
            response_data['answers'][question_id] = {
                'question': question_text,
                'answer': answer,
                'type': user_response.question.question_type
            }
        
        export_data['responses'].append(response_data)
    
    return JsonResponse(export_data, json_dumps_params={'ensure_ascii': False, 'indent': 2})