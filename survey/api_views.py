from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views import View
from django.db import transaction
from django.utils import timezone
import json
import random
import string
from datetime import datetime, timedelta
from .models import Survey, Question, QuestionOption, UserResponse, SurveyResponse
from contributor.models import Contributor, DeviceInfo, OTPVerification


class SurveyAPIView(View):
    """API View for survey operations"""
    
    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get(self, request, survey_id=None):
        """Get survey data"""
        try:
            if survey_id:
                # Get specific survey
                survey = Survey.objects.get(id=survey_id, is_active=True)
            else:
                # Get first active survey
                survey = Survey.objects.filter(is_active=True).first()
                
            if not survey:
                return JsonResponse({
                    'success': False,
                    'error': 'No active survey found'
                }, status=404)

            # Get questions with options
            questions = []
            for question in survey.question_set.filter(is_active=True).order_by('question_order'):
                question_data = {
                    'id': question.id,
                    'text': question.question_text,
                    'question_type': question.question_type,
                    'is_required': question.is_required,
                    'help_text': question.help_text,
                    'question_order': question.question_order,
                    'options': []
                }
                
                # Add options for choice questions
                if question.requires_options():
                    options = question.get_options()
                    if options:
                        question_data['options'] = [
                            {
                                'id': opt.id,
                                'option_text': opt.option_text,
                                'option_order': opt.option_order
                            }
                            for opt in options
                        ]
                    else:
                        # Fallback to score options for score questions
                        if question.question_type == 'scores':
                            question_data['options'] = [str(i) for i in range(1, 11)]
                
                questions.append(question_data)

            survey_data = {
                'id': survey.id,
                'title': survey.title,
                'description': survey.description,
                'is_active': survey.is_active,
                'questions': questions
            }

            return JsonResponse({
                'success': True,
                'data': survey_data
            })

        except Survey.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Survey not found'
            }, status=404)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def save_answer(request):
    """Save individual answer"""
    try:
        data = json.loads(request.body)
        question_id = data.get('question_id')  # Match frontend field name
        answer_data = data.get('answer_text')  # Match frontend field name
        
        # Get or create contributor (for now, use a temporary ID)
        session_id = data.get('session_id', 'anonymous')
        # Use a shorter anonymous phone number that fits the 11-character limit
        contributor_phone = session_id[:11] if len(session_id) <= 11 else 'temp_user'
        
        # Get device info from request or use defaults
        device_data = data.get('device_info', {})
        
        contributor, created = Contributor.objects.get_or_create(
            phone_number=contributor_phone,
            defaults={
                'device_info': DeviceInfo.objects.create(
                    name=device_data.get('name', 'Unknown'),
                    device_type=device_data.get('device_type', 'Unknown'),
                    os_name=device_data.get('os_name', 'Unknown'),
                    browser_name=device_data.get('browser_name', 'Unknown'),
                    device_id=device_data.get('device_id', 'Unknown'),
                    ip_address=request.META.get('REMOTE_ADDR', '127.0.0.1')
                )
            }
        )
        
        question = Question.objects.get(id=question_id)
        
        # Create or update user response
        user_response, created = UserResponse.objects.get_or_create(
            contributor=contributor,
            question=question
        )
        
        # Set response based on question type
        if question.question_type == 'text':
            user_response.text_response = answer_data
        elif question.question_type == 'scores':
            user_response.score_response = int(answer_data)
        elif question.question_type == 'single_choice':
            if isinstance(answer_data, (int, str)):
                # If answer_data is option ID
                try:
                    option = QuestionOption.objects.get(id=int(answer_data))
                    user_response.selected_option = option
                except (QuestionOption.DoesNotExist, ValueError):
                    # If answer_data is option text, find by text
                    option = QuestionOption.objects.filter(
                        question=question, 
                        option_text=str(answer_data)
                    ).first()
                    if option:
                        user_response.selected_option = option
        elif question.question_type == 'multiple_choice':
            if isinstance(answer_data, list):
                user_response.save()  # Save first to get ID
                option_ids = []
                for item in answer_data:
                    try:
                        option = QuestionOption.objects.get(id=int(item))
                        option_ids.append(option.id)
                    except (QuestionOption.DoesNotExist, ValueError):
                        # If item is option text
                        option = QuestionOption.objects.filter(
                            question=question,
                            option_text=str(item)
                        ).first()
                        if option:
                            option_ids.append(option.id)
                
                user_response.selected_options.set(option_ids)
        
        user_response.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Answer saved successfully'
        })
        
    except Question.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Question not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@csrf_exempt  
@require_http_methods(["POST"])
def submit_survey(request):
    """Submit complete survey"""
    try:
        data = json.loads(request.body)
        phone = data.get('phone')
        answers = data.get('answers', {})
        device_info_data = data.get('deviceInfo', {})
        fingerprint = data.get('fingerprint', '')
        
        # Debug: Print received data
        print(f"DEBUG - Received survey data:")
        print(f"  Phone: {phone}")
        print(f"  Answers count: {len(answers)}")
        print(f"  Answers: {answers}")
        print(f"  Device info: {device_info_data}")
        
        # Check if phone number is verified via OTP
        verified_otp = OTPVerification.objects.filter(
            phone_number=phone,
            is_verified=True
        ).exists()
        
        if not verified_otp:
            return JsonResponse({
                'success': False,
                'error': 'Phone number must be verified before submitting survey'
            }, status=400)
        
        with transaction.atomic():
            # Create or get contributor
            # Generate a unique device_id if not provided
            import uuid
            unique_device_id = device_info_data.get('device_id') or f"device_{uuid.uuid4().hex[:8]}"
            
            device_info, created = DeviceInfo.objects.get_or_create(
                device_id=unique_device_id,
                defaults={
                    'name': device_info_data.get('name', 'Unknown'),
                    'device_type': device_info_data.get('device_type', 'Unknown'),
                    'os_name': device_info_data.get('os_name', 'Unknown'),
                    'browser_name': device_info_data.get('browser_name', 'Unknown'),
                    'ip_address': request.META.get('REMOTE_ADDR', '127.0.0.1')
                }
            )
            
            contributor, created = Contributor.objects.get_or_create(
                phone_number=phone,
                defaults={
                    'device_info': device_info,
                    'is_phone_verified': True,
                    'verified_at': timezone.now()
                }
            )
            
            # Ensure existing contributor is marked as verified if they have verified OTP
            if not created and not contributor.is_phone_verified:
                contributor.is_phone_verified = True
                contributor.verified_at = timezone.now()
                contributor.save()
            
            # Get the survey (assuming first active survey)
            survey = Survey.objects.filter(is_active=True).first()
            if not survey:
                return JsonResponse({
                    'success': False,
                    'error': 'No active survey found'
                }, status=404)
            
            # Save individual question responses
            for question_id, answer_data in answers.items():
                try:
                    question = Question.objects.get(id=int(question_id), survey=survey)
                    
                    # Create or update user response
                    user_response, created = UserResponse.objects.get_or_create(
                        contributor=contributor,
                        question=question,
                        defaults={}
                    )
                    
                    # Set response based on question type
                    if question.question_type == 'text':
                        user_response.text_response = str(answer_data)
                    elif question.question_type == 'score':
                        user_response.score_response = int(answer_data) if answer_data else 0
                    elif question.question_type == 'single_choice':
                        if answer_data:
                            try:
                                option = QuestionOption.objects.get(id=int(answer_data), question=question)
                                user_response.selected_option = option
                            except (QuestionOption.DoesNotExist, ValueError):
                                # Try to find by text
                                option = QuestionOption.objects.filter(
                                    question=question, 
                                    option_text=str(answer_data)
                                ).first()
                                if option:
                                    user_response.selected_option = option
                    elif question.question_type == 'multiple_choice':
                        if isinstance(answer_data, list):
                            user_response.save()  # Save first to get ID
                            option_ids = []
                            for item in answer_data:
                                try:
                                    option = QuestionOption.objects.get(id=int(item), question=question)
                                    option_ids.append(option.id)
                                except (QuestionOption.DoesNotExist, ValueError):
                                    # Try to find by text
                                    option = QuestionOption.objects.filter(
                                        question=question,
                                        option_text=str(item)
                                    ).first()
                                    if option:
                                        option_ids.append(option.id)
                            
                            user_response.selected_options.set(option_ids)
                    
                    user_response.save()
                    
                except Question.DoesNotExist:
                    print(f"Warning: Question with ID {question_id} not found")
                    continue
                except Exception as e:
                    print(f"Error saving response for question {question_id}: {e}")
                    continue

            # Create survey response
            survey_response, created = SurveyResponse.objects.get_or_create(
                survey=survey,
                contributor=contributor,
                defaults={
                    'completed_at': datetime.now(),
                    'is_completed': True,
                    'is_verified': True,  # Mark as verified since OTP was verified
                    'verified_at': timezone.now(),
                    'ip_address': request.META.get('REMOTE_ADDR', '127.0.0.1'),
                    'user_agent': request.META.get('HTTP_USER_AGENT', '')
                }
            )
            
            if not created:
                # Update existing response
                survey_response.completed_at = datetime.now()
                survey_response.is_completed = True
                survey_response.is_verified = True
                survey_response.verified_at = timezone.now()
                survey_response.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Survey submitted successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def check_completion(request):
    """Check if user has completed the survey"""
    try:
        data = json.loads(request.body)
        phone = data.get('phone')
        survey_id = data.get('surveyId')
        
        if survey_id:
            survey = Survey.objects.get(id=survey_id)
        else:
            survey = Survey.objects.filter(is_active=True).first()
            
        if not survey:
            return JsonResponse({
                'success': False,
                'completed': False,
                'error': 'Survey not found'
            })
            
        # Check if user exists and has completed this survey
        try:
            contributor = Contributor.objects.get(phone_number=phone)
            survey_response = SurveyResponse.objects.get(
                survey=survey,
                contributor=contributor,
                is_completed=True
            )
            return JsonResponse({
                'success': True,
                'completed': True
            })
        except (Contributor.DoesNotExist, SurveyResponse.DoesNotExist):
            return JsonResponse({
                'success': True,
                'completed': False
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'completed': False,
            'error': str(e)
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def send_otp(request):
    """Send OTP code to phone number"""
    try:
        data = json.loads(request.body)
        phone = data.get('phone')
        
        if not phone:
            return JsonResponse({
                'success': False,
                'error': 'Phone number is required'
            }, status=400)
        
        # Generate 6-digit OTP code
        otp_code = ''.join(random.choices(string.digits, k=6))
        
        # Clean up old unverified OTP records for this phone
        OTPVerification.objects.filter(
            phone_number=phone,
            is_verified=False
        ).delete()
        
        # Create new OTP record
        otp_verification = OTPVerification.objects.create(
            phone_number=phone,
            otp_code=otp_code,
            expires_at=timezone.now() + timedelta(minutes=5),  # 5 minute expiry
            is_verified=False,
            attempts=0
        )
        
        # TODO: In production, integrate with SMS service to send OTP
        # For development, we'll just return success
        print(f"OTP for {phone}: {otp_code}")  # For development only
        
        return JsonResponse({
            'success': True,
            'message': 'OTP sent successfully',
            'debug_otp': otp_code  # Remove this in production
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def verify_otp(request):
    """Verify OTP code and mark phone as verified"""
    try:
        data = json.loads(request.body)
        phone = data.get('phone')
        otp_code = data.get('otp_code')
        
        if not phone or not otp_code:
            return JsonResponse({
                'success': False,
                'error': 'Phone number and OTP code are required'
            }, status=400)
        
        try:
            # Get the most recent OTP verification record for this phone
            otp_verification = OTPVerification.objects.filter(
                phone_number=phone,
                is_verified=False
            ).order_by('-created_at').first()
            
            if not otp_verification:
                return JsonResponse({
                    'success': False,
                    'error': 'No valid OTP found for this phone number. Please request a new OTP.'
                }, status=404)
            
            # Check if OTP has expired
            if timezone.now() > otp_verification.expires_at:
                return JsonResponse({
                    'success': False,
                    'error': 'OTP has expired. Please request a new one.'
                }, status=400)
            
            # Check attempts limit
            if otp_verification.attempts >= 3:
                return JsonResponse({
                    'success': False,
                    'error': 'Too many failed attempts. Please request a new OTP.'
                }, status=400)
            
            # Verify OTP code
            if otp_verification.otp_code != otp_code:
                otp_verification.attempts += 1
                otp_verification.save()
                
                remaining_attempts = 3 - otp_verification.attempts
                if remaining_attempts > 0:
                    return JsonResponse({
                        'success': False,
                        'error': f'Invalid OTP. {remaining_attempts} attempts remaining.'
                    }, status=400)
                else:
                    return JsonResponse({
                        'success': False,
                        'error': 'Invalid OTP. Maximum attempts reached. Please request a new OTP.'
                    }, status=400)
            
            # OTP is valid - mark as verified and verify phone
            with transaction.atomic():
                otp_verification.is_verified = True
                otp_verification.save()
                
                # Update contributor phone verification status if contributor exists
                try:
                    contributor = Contributor.objects.get(phone_number=phone)
                    contributor.is_phone_verified = True
                    contributor.verified_at = timezone.now()
                    contributor.save()
                    
                    # Mark any pending survey responses as verified
                    pending_responses = SurveyResponse.objects.filter(
                        contributor=contributor,
                        is_verified=False
                    )
                    for response in pending_responses:
                        response.is_verified = True
                        response.verified_at = timezone.now()
                        response.save()
                except Contributor.DoesNotExist:
                    # Contributor will be created later when they submit survey
                    # We just mark the OTP as verified for now
                    pass
            
            return JsonResponse({
                'success': True,
                'message': 'Phone number verified successfully'
            })
            
        except Contributor.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'User not found'
            }, status=404)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)