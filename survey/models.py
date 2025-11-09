from django.db import models

from contributor.models import Contributor

QuestionTypes = (
    ('single_choice', 'تک گزینه‌ای'),
    ('multiple_choice', 'چند گزینه‌ای'),
    ('text', 'متن'),
    ('score', 'امتیاز'),
)

Scores = (
    (1, '1'),
    (2, '2'),
    (3, '3'),
    (4, '4'),
    (5, '5'),
    (6, '6'),
    (7, '7'),
    (8, '8'),
    (9, '9'),
    (10, '10'),
)

class Survey(models.Model):
    title = models.CharField(max_length=200, verbose_name='عنوان')
    description = models.TextField(verbose_name='توضیحات')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        verbose_name = 'نظرسنجی'
        verbose_name_plural = 'نظرسنجی‌ها'

    def __str__(self):
        return self.title


class QuestionSection(models.Model):
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, verbose_name='نظرسنجی')
    title = models.CharField(max_length=200, verbose_name='عنوان بخش')
    description = models.TextField(verbose_name='توضیحات بخش')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        verbose_name = 'بخش سوالات'
        verbose_name_plural = 'بخش‌های سوالات'

    def __str__(self):
        return f"{self.title} - {self.survey.title}"

class Question(models.Model):
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, verbose_name='نظرسنجی')
    section = models.ForeignKey(QuestionSection, on_delete=models.CASCADE, verbose_name='بخش سوالات')
    question_type = models.CharField(max_length=20, choices=QuestionTypes, verbose_name='نوع سوال')
    question_text = models.TextField(verbose_name='متن سوال')
    is_required = models.BooleanField(default=True, verbose_name='اجباری')
    help_text = models.TextField(blank=True, null=True, verbose_name='متن راهنما')
    question_order = models.PositiveIntegerField(default=1, verbose_name='ترتیب سوال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        verbose_name = 'سوال'
        verbose_name_plural = 'سوالات'
        ordering = ['question_order']

    def __str__(self):
        return f"{self.question_text[:50]}... - {self.survey.title}"

    def requires_options(self):
        """Check if this question type requires options"""
        return self.question_type in ['single_choice', 'multiple_choice']

    def get_options(self):
        """Get all active options for this question"""
        if self.requires_options():
            return self.options.filter(is_active=True).order_by('option_order')
        return None

    def has_options(self):
        """Check if question has any options defined"""
        return self.requires_options() and self.options.filter(is_active=True).exists()

    def get_response_count(self):
        """Get count of responses for this question"""
        return UserResponse.objects.filter(question=self).count()

    def validate_response(self, response_data):
        """Validate response data based on question type"""
        if self.question_type == 'text':
            return 'text_response' in response_data and response_data['text_response']
        elif self.question_type == 'score':
            score = response_data.get('score_response')
            return score and 1 <= int(score) <= 10
        elif self.question_type == 'single_choice':
            return 'selected_option' in response_data and response_data['selected_option']
        elif self.question_type == 'multiple_choice':
            return 'selected_options' in response_data and response_data['selected_options']
        return False

class TextAnswer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, verbose_name='سوال')
    answer_text = models.TextField(verbose_name='متن پاسخ')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        verbose_name = 'متن پاسخ'
        verbose_name_plural = 'پاسخ‌ها متنی'

    def __str__(self):
        return f"{self.answer_text} - {self.question.question_text}"

class ScoreAnswer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, verbose_name='سوال')
    score = models.IntegerField(choices=Scores, verbose_name='امتیاز')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        verbose_name = 'پاسخ امتیازی'
        verbose_name_plural = 'پاسخ‌ها امتیازی'

    def __str__(self):
        return f"{self.score} - {self.question.question_text}"

# Model for storing available options for single_choice and multiple_choice questions
class QuestionOption(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options', verbose_name='سوال')
    option_text = models.CharField(max_length=500, verbose_name='متن گزینه')
    option_order = models.PositiveIntegerField(default=1, verbose_name='ترتیب گزینه')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')

    class Meta:
        verbose_name = 'گزینه سوال'
        verbose_name_plural = 'گزینه‌های سوال'
        ordering = ['option_order']
        unique_together = ['question', 'option_order']

    def __str__(self):
        return f"{self.option_text} - {self.question.question_text}"

# Model for storing user responses (replaces the confusing ChoiceAnswer)
class UserResponse(models.Model):
    contributor = models.ForeignKey(Contributor, on_delete=models.CASCADE, verbose_name='مشارکت‌کننده')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, verbose_name='سوال')
    
    # For text questions
    text_response = models.TextField(null=True, blank=True, verbose_name='پاسخ متنی')
    
    # For score questions
    score_response = models.IntegerField(choices=Scores, null=True, blank=True, verbose_name='امتیاز')
    
    # For single_choice questions (one selected option)
    selected_option = models.ForeignKey(
        QuestionOption, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='single_selections',
        verbose_name='گزینه انتخاب شده'
    )
    
    # For multiple_choice questions (multiple selected options)
    selected_options = models.ManyToManyField(
        QuestionOption,
        blank=True,
        related_name='multiple_selections', 
        verbose_name='گزینه‌های انتخاب شده'
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')

    class Meta:
        verbose_name = 'پاسخ کاربر'
        verbose_name_plural = 'پاسخ‌های کاربران'
        unique_together = ['contributor', 'question']  # Each user can answer each question only once

    def __str__(self):
        return f"{self.contributor.phone_number} - {self.question.question_text[:50]}..."

    def get_response_display(self):
        """Get a readable display of the response based on question type"""
        if self.question.question_type == 'text':
            return self.text_response
        elif self.question.question_type == 'score':
            return f"امتیاز: {self.score_response}"
        elif self.question.question_type == 'single_choice':
            return self.selected_option.option_text if self.selected_option else None
        elif self.question.question_type == 'multiple_choice':
            return ", ".join([opt.option_text for opt in self.selected_options.all()])
        return None

# Updated model for completed surveys
class SurveyResponse(models.Model):
    """Represents a completed survey by a contributor"""
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, verbose_name='نظرسنجی')
    contributor = models.ForeignKey(Contributor, on_delete=models.CASCADE, verbose_name='مشارکت‌کننده')
    started_at = models.DateTimeField(auto_now_add=True, verbose_name='شروع پاسخ‌گویی')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='تکمیل پاسخ‌گویی')
    is_completed = models.BooleanField(default=False, verbose_name='تکمیل شده')
    is_verified = models.BooleanField(default=False, verbose_name='تایید شده')
    verified_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ تایید')
    
    # Additional metadata
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='آدرس IP')
    user_agent = models.TextField(null=True, blank=True, verbose_name='مرورگر کاربر')

    class Meta:
        verbose_name = 'پاسخ نظرسنجی'
        verbose_name_plural = 'پاسخ‌های نظرسنجی'
        unique_together = ['survey', 'contributor']  # Each contributor can respond to each survey only once

    def __str__(self):
        status = "✓" if self.is_verified else "⏳"
        completion = "✓" if self.is_completed else "○"
        return f"{status}{completion} {self.survey.title} - {self.contributor.phone_number}"

    def get_completion_percentage(self):
        """Calculate completion percentage"""
        total_questions = self.survey.question_set.filter(is_active=True).count()
        if total_questions == 0:
            return 0
        
        answered_questions = UserResponse.objects.filter(
            contributor=self.contributor,
            question__survey=self.survey
        ).count()
        
        return (answered_questions / total_questions) * 100

    def get_responses(self):
        """Get all user responses for this survey"""
        return UserResponse.objects.filter(
            contributor=self.contributor,
            question__survey=self.survey
        ).select_related('question', 'selected_option').prefetch_related('selected_options')

# Keep TextAnswer and ScoreAnswer for backward compatibility or specific use cases
# But the main response handling should use UserResponse model