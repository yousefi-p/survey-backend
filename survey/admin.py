from django.contrib import admin
from django.forms import inlineformset_factory, ModelForm, formset_factory
from django.db import models, transaction
from django.forms import widgets
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import render
from django.urls import reverse, path
from django.template.response import TemplateResponse
from django.utils.html import format_html
from .models import (
    Question, QuestionSection, Survey, QuestionOption, UserResponse, 
    SurveyResponse, TextAnswer, ScoreAnswer
)
from contributor.models import Contributor


# Custom form for creating complete surveys
class SurveyCreationForm(ModelForm):
    class Meta:
        model = Survey
        fields = ['title', 'description', 'is_active']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].widget.attrs.update({
            'style': 'font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right; font-size: 16px;'
        })
        self.fields['description'].widget.attrs.update({
            'rows': 4,
            'style': 'font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right;'
        })

# Inline classes for nested forms - Modified for proper dependency handling
class QuestionSectionInline(admin.StackedInline):
    model = QuestionSection
    extra = 1
    fields = ('title', 'description', 'is_active')
    classes = ('wide',)
    
    verbose_name = "بخش سوالات"
    verbose_name_plural = "بخش‌های سوالات"
    
    formfield_overrides = {
        models.CharField: {'widget': widgets.TextInput(attrs={
            'style': 'font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right;'
        })},
        models.TextField: {'widget': widgets.Textarea(attrs={
            'rows': 3, 
            'style': 'font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right;'
        })},
    }

# Question inline that will be used in Survey admin  
class QuestionInlineBySurvey(admin.StackedInline):
    model = Question
    extra = 1
    fields = ('section', 'question_type', 'question_text', 'is_required', 'help_text', 'question_order', 'is_active')
    classes = ('wide',)
    
    verbose_name = "سوال"
    verbose_name_plural = "سوالات"
    
    formfield_overrides = {
        models.TextField: {'widget': widgets.Textarea(attrs={
            'rows': 4, 
            'cols': 80, 
            'style': 'font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right;'
        })},
    }

# Question inline for sections  
class QuestionInlineBySection(admin.StackedInline):
    model = Question
    extra = 1
    fields = ('question_type', 'question_text', 'is_required', 'help_text', 'question_order', 'is_active')
    classes = ('wide',)
    
    verbose_name = "سوال"
    verbose_name_plural = "سوالات"
    
    formfield_overrides = {
        models.TextField: {'widget': widgets.Textarea(attrs={
            'rows': 4, 
            'cols': 80, 
            'style': 'font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right;'
        })},
    }

# Inline for Question Options (for choice-based questions)
class QuestionOptionInline(admin.TabularInline):
    model = QuestionOption
    extra = 1
    fields = ('option_text', 'option_order', 'is_active')
    ordering = ('option_order',)
    
    verbose_name = "گزینه سوال"
    verbose_name_plural = "گزینه‌های سوال"
    
    formfield_overrides = {
        models.CharField: {'widget': widgets.TextInput(attrs={
            'style': 'font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right;'
        })},
    }

# Inline for User Responses (for viewing responses to questions)
class UserResponseInline(admin.StackedInline):
    model = UserResponse
    extra = 0
    readonly_fields = ('created_at', 'updated_at', 'get_response_display')
    fields = ('contributor', 'text_response', 'score_response', 'selected_option', 'get_response_display', 'created_at')
    classes = ('collapse',)
    
    verbose_name = "پاسخ کاربر"
    verbose_name_plural = "پاسخ‌های کاربران"
    
    def get_response_display(self, obj):
        if obj:
            return obj.get_response_display()
        return "-"
    get_response_display.short_description = 'پیش‌نمایش پاسخ'

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('survey', 'section', 'question_type', 'question_text_preview', 'is_required', 'has_options', 'get_response_count', 'is_active')
    search_fields = ('question_text',)
    list_filter = ('question_type', 'is_required', 'is_active', 'survey', 'section')
    readonly_fields = ('created_at', 'updated_at', 'get_response_count', 'has_options')
    inlines = [QuestionOptionInline, UserResponseInline]
    ordering = ('survey', 'section', 'question_order')

    fieldsets = (
        ('اطلاعات اصلی سوال', {
            'fields': ('survey', 'section', 'question_type', 'question_text', 'is_required', 'help_text'),
            'classes': ('wide',)
        }),
        ('تنظیمات', {
            'fields': ('question_order', 'is_active'),
        }),
        ('آمار', {
            'fields': ('get_response_count', 'has_options'),
            'classes': ('collapse',)
        }),
        ('تاریخ‌ها', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def question_text_preview(self, obj):
        return obj.question_text[:50] + '...' if len(obj.question_text) > 50 else obj.question_text
    question_text_preview.short_description = 'متن سوال'

    def get_response_count(self, obj):
        return obj.get_response_count()
    get_response_count.short_description = 'تعداد پاسخ‌ها'

    def has_options(self, obj):
        if obj.requires_options():
            return "✅" if obj.has_options() else "❌ نیاز به گزینه"
        return "➖ بدون گزینه"
    has_options.short_description = 'وضعیت گزینه‌ها'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('survey', 'section').prefetch_related('options')

@admin.register(QuestionSection)
class QuestionSectionAdmin(admin.ModelAdmin):
    list_display = ('survey', 'title', 'created_at', 'is_active', 'get_questions_count')
    search_fields = ('title', 'description')
    list_filter = ('is_active', 'survey')
    readonly_fields = ('created_at', 'updated_at', 'get_questions_count')
    inlines = [QuestionInlineBySection]

    fieldsets = (
        (None, {
            'fields': ('survey', 'title', 'description', 'is_active')
        }),
        ('آمار', {
            'fields': ('get_questions_count',),
            'classes': ('collapse',)
        }),
        ('تاریخ‌ها', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_questions_count(self, obj):
        if obj.pk:
            return obj.question_set.count()
        return 0
    get_questions_count.short_description = 'تعداد سوالات'

@admin.register(Survey)
class SurveyAdmin(admin.ModelAdmin):
    list_display = ('title', 'get_status_display', 'get_sections_count', 'get_questions_count', 'get_responses_count', 'created_at')
    search_fields = ('title', 'description')
    list_filter = ('is_active', 'created_at')
    readonly_fields = ('created_at', 'updated_at', 'get_sections_count', 'get_questions_count', 'get_responses_count', 'get_completion_rate')
    inlines = [QuestionSectionInline]
    form = SurveyCreationForm
    
    # Custom templates
    change_form_template = 'admin/survey/survey/change_form.html'
    change_list_template = 'admin/survey/survey/change_list.html'

    fieldsets = (
        ('اطلاعات اصلی نظرسنجی', {
            'fields': ('title', 'description', 'is_active'),
            'classes': ('wide',)
        }),
        ('آمار و گزارش', {
            'fields': ('get_sections_count', 'get_questions_count', 'get_responses_count', 'get_completion_rate'),
            'classes': ('collapse', 'wide'),
        }),
        ('اطلاعات سیستمی', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_status_display(self, obj):
        if obj.is_active:
            return "🟢 فعال"
        return "🔴 غیرفعال"
    get_status_display.short_description = 'وضعیت'

    def get_sections_count(self, obj):
        count = obj.questionsection_set.count()
        return f"📂 {count} بخش"
    get_sections_count.short_description = 'تعداد بخش‌ها'

    def get_questions_count(self, obj):
        count = obj.question_set.count()
        return f"❓ {count} سوال"
    get_questions_count.short_description = 'تعداد سوالات'

    def get_responses_count(self, obj):
        count = SurveyResponse.objects.filter(survey=obj).count()
        return f"📊 {count} پاسخ"
    get_responses_count.short_description = 'تعداد پاسخ‌ها'

    def get_completion_rate(self, obj):
        total_questions = obj.question_set.filter(is_active=True).count()
        if total_questions == 0:
            return "0%"
        
        # Calculate average completion rate based on SurveyResponse
        survey_responses = SurveyResponse.objects.filter(survey=obj)
        if not survey_responses.exists():
            return "0%"
        
        total_completion = 0
        completed_surveys = 0
        
        for survey_response in survey_responses:
            completion_rate = survey_response.get_completion_percentage()
            total_completion += completion_rate
            completed_surveys += 1
        
        if completed_surveys == 0:
            return "0%"
            
        avg_completion = total_completion / completed_surveys
        return f"{avg_completion:.1f}%"
    get_completion_rate.short_description = 'نرخ تکمیل'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.prefetch_related('questionsection_set', 'question_set')

    def save_model(self, request, obj, form, change):
        """
        Custom save method with proper transaction handling for foreign key dependencies
        """
        with transaction.atomic():
            # First save the survey
            super().save_model(request, obj, form, change)
            
            # Add success message with survey details
            if not change:
                self.message_user(request, f'نظرسنجی "{obj.title}" با موفقیت ایجاد شد. اکنون می‌توانید بخش‌ها و سوالات را اضافه کنید.')
            else:
                self.message_user(request, f'نظرسنجی "{obj.title}" بروزرسانی شد.')

    def save_formset(self, request, form, formset, change):
        """
        Custom formset save with proper foreign key handling
        """
        with transaction.atomic():
            # Save the main form first to ensure survey exists
            if hasattr(form, 'save'):
                form.save()
            
            # Save formset instances
            instances = formset.save(commit=False)
            
            for instance in instances:
                if hasattr(instance, 'survey') and not instance.survey:
                    instance.survey = form.instance
                instance.save()
                
            # Handle deleted instances
            for obj in formset.deleted_objects:
                obj.delete()
                
            formset.save_m2m()

    def response_add(self, request, obj, post_url_continue=None):
        """
        Custom response after adding a survey - redirect to edit to add sections/questions
        """
        if '_continue' in request.POST or '_addanother' not in request.POST:
            # Redirect to the change form so user can add sections and questions
            return HttpResponseRedirect(
                reverse('admin:survey_survey_change', args=[obj.pk])
            )
        return super().response_add(request, obj, post_url_continue)

    # Custom admin actions
    def make_active(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} نظرسنجی فعال شد.')
    make_active.short_description = "فعال کردن نظرسنجی‌های انتخاب شده"

    def make_inactive(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} نظرسنجی غیرفعال شد.')
    make_inactive.short_description = "غیرفعال کردن نظرسنجی‌های انتخاب شده"

    def duplicate_survey(self, request, queryset):
        for survey in queryset:
            # Create a copy of the survey
            new_survey = Survey.objects.create(
                title=f"{survey.title} (کپی)",
                description=survey.description,
                is_active=False
            )
            
            # Copy sections
            for section in survey.questionsection_set.all():
                new_section = QuestionSection.objects.create(
                    survey=new_survey,
                    title=section.title,
                    description=section.description,
                    is_active=section.is_active
                )
                
                # Copy questions and their options
                for question in section.question_set.all():
                    new_question = Question.objects.create(
                        survey=new_survey,
                        section=new_section,
                        question_type=question.question_type,
                        question_text=question.question_text,
                        is_required=question.is_required,
                        help_text=question.help_text,
                        question_order=question.question_order,
                        is_active=question.is_active
                    )
                    
                    # Copy question options if any
                    for option in question.options.all():
                        QuestionOption.objects.create(
                            question=new_question,
                            option_text=option.option_text,
                            option_order=option.option_order,
                            is_active=option.is_active
                        )
        
        self.message_user(request, f'{len(queryset)} نظرسنجی با تمام گزینه‌ها کپی شد.')
    duplicate_survey.short_description = "کپی کردن نظرسنجی‌های انتخاب شده"

    actions = ['make_active', 'make_inactive', 'duplicate_survey']
    
    def get_urls(self):
        """Add custom URLs for enhanced survey creation"""
        urls = super().get_urls()
        custom_urls = [
            path('create-complete/', 
                 self.admin_site.admin_view(self.create_complete_survey),
                 name='survey_survey_create_complete'),
        ]
        return custom_urls + urls
    
    def create_complete_survey(self, request):
        """
        Custom view for creating a complete survey with sections and questions in one form
        """
        if request.method == 'POST':
            try:
                with transaction.atomic():
                    # Create the survey
                    survey_data = {
                        'title': request.POST.get('title'),
                        'description': request.POST.get('description', ''),
                        'is_active': request.POST.get('is_active') == 'on'
                    }
                    
                    survey = Survey.objects.create(**survey_data)
                    
                    # Process sections and questions
                    sections_data = []
                    questions_data = []
                    
                    # Parse form data for sections
                    for key, value in request.POST.items():
                        if key.startswith('section_'):
                            parts = key.split('_')
                            if len(parts) >= 3:
                                section_idx = parts[1]
                                field = '_'.join(parts[2:])
                                
                                # Ensure section exists in data
                                while len(sections_data) <= int(section_idx):
                                    sections_data.append({})
                                
                                sections_data[int(section_idx)][field] = value
                    
                    # Parse form data for questions
                    for key, value in request.POST.items():
                        if key.startswith('question_'):
                            parts = key.split('_')
                            if len(parts) >= 4:
                                section_idx = parts[1]
                                question_idx = parts[2]
                                field = '_'.join(parts[3:])
                                
                                # Ensure question structure exists
                                while len(questions_data) <= int(section_idx):
                                    questions_data.append([])
                                while len(questions_data[int(section_idx)]) <= int(question_idx):
                                    questions_data[int(section_idx)].append({})
                                
                                questions_data[int(section_idx)][int(question_idx)][field] = value
                    
                    # Create sections and questions
                    for i, section_data in enumerate(sections_data):
                        if section_data.get('title'):
                            section = QuestionSection.objects.create(
                                survey=survey,
                                title=section_data.get('title', ''),
                                description=section_data.get('description', ''),
                                is_active=section_data.get('is_active') == 'on'
                            )
                            
                            # Create questions for this section
                            if i < len(questions_data):
                                for question_data in questions_data[i]:
                                    if question_data.get('text'):
                                        Question.objects.create(
                                            survey=survey,
                                            section=section,
                                            question_type=question_data.get('type', 'text'),
                                            question_text=question_data.get('text', ''),
                                            is_active=question_data.get('is_active') == 'on'
                                        )
                    
                    self.message_user(request, f'نظرسنجی کامل "{survey.title}" با موفقیت ایجاد شد!')
                    return HttpResponseRedirect(reverse('admin:survey_survey_change', args=[survey.pk]))
                    
            except Exception as e:
                self.message_user(request, f'خطا در ایجاد نظرسنجی: {str(e)}', level='ERROR')
        
        # Render the creation form
        context = {
            'title': 'ایجاد نظرسنجی کامل',
            'opts': self.model._meta,
            'has_view_permission': True,
            'has_add_permission': True,
        }
        
        return TemplateResponse(
            request, 
            'admin/survey/create_complete_survey.html', 
            context
        )
    
    def changelist_view(self, request, extra_context=None):
        """Add custom button to survey list"""
        extra_context = extra_context or {}
        extra_context['create_complete_url'] = reverse('admin:survey_survey_create_complete')
        return super().changelist_view(request, extra_context)

    class Media:
        css = {
            'all': ('admin/css/survey_admin.css',)
        }
        js = ('admin/js/survey_admin.js',)

# Admin classes for new models
@admin.register(QuestionOption)
class QuestionOptionAdmin(admin.ModelAdmin):
    list_display = ('question', 'option_text', 'option_order', 'is_active', 'get_selection_count')
    search_fields = ('option_text', 'question__question_text')
    list_filter = ('is_active', 'question__survey', 'question__question_type')
    readonly_fields = ('created_at', 'updated_at', 'get_selection_count')
    ordering = ('question', 'option_order')

    fieldsets = (
        ('اطلاعات گزینه', {
            'fields': ('question', 'option_text', 'option_order', 'is_active')
        }),
        ('آمار', {
            'fields': ('get_selection_count',),
            'classes': ('collapse',)
        }),
        ('تاریخ‌ها', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_selection_count(self, obj):
        # Count selections for both single and multiple choice
        single_count = obj.single_selections.count()
        multiple_count = obj.multiple_selections.count()
        return f"تک‌انتخابی: {single_count}, چندانتخابی: {multiple_count}"
    get_selection_count.short_description = 'تعداد انتخاب‌ها'

@admin.register(UserResponse)
class UserResponseAdmin(admin.ModelAdmin):
    list_display = ('contributor', 'question', 'get_question_type', 'get_response_preview', 'created_at')
    search_fields = ('contributor__phone_number', 'question__question_text', 'text_response')
    list_filter = ('question__question_type', 'question__survey', 'created_at')
    readonly_fields = ('created_at', 'updated_at', 'get_response_display')
    filter_horizontal = ('selected_options',)

    fieldsets = (
        ('اطلاعات اصلی', {
            'fields': ('contributor', 'question')
        }),
        ('پاسخ‌های مختلف', {
            'fields': ('text_response', 'score_response', 'selected_option', 'selected_options'),
            'description': 'بسته به نوع سوال، فقط یکی از این فیلدها پر می‌شود'
        }),
        ('پیش‌نمایش', {
            'fields': ('get_response_display',),
            'classes': ('collapse',)
        }),
        ('تاریخ‌ها', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_question_type(self, obj):
        return obj.question.get_question_type_display()
    get_question_type.short_description = 'نوع سوال'

    def get_response_preview(self, obj):
        response = obj.get_response_display()
        if response:
            return response[:50] + '...' if len(str(response)) > 50 else response
        return '-'
    get_response_preview.short_description = 'پیش‌نمایش پاسخ'

    def get_response_display(self, obj):
        return obj.get_response_display()
    get_response_display.short_description = 'پاسخ کامل'

@admin.register(SurveyResponse)
class SurveyResponseAdmin(admin.ModelAdmin):
    list_display = ('survey', 'contributor', 'is_completed', 'is_verified', 'get_completion_percentage', 'started_at', 'completed_at', 'verified_at')
    search_fields = ('survey__title', 'contributor__phone_number')
    list_filter = ('is_completed', 'is_verified', 'survey', 'started_at', 'verified_at')
    readonly_fields = ('started_at', 'get_completion_percentage', 'get_responses_count')

    fieldsets = (
        ('اطلاعات اصلی', {
            'fields': ('survey', 'contributor', 'is_completed')
        }),
        ('وضعیت تایید', {
            'fields': ('is_verified', 'verified_at')
        }),
        ('زمان‌بندی', {
            'fields': ('started_at', 'completed_at')
        }),
        ('آمار', {
            'fields': ('get_completion_percentage', 'get_responses_count'),
            'classes': ('collapse',)
        }),
        ('اطلاعات فنی', {
            'fields': ('ip_address', 'user_agent'),
            'classes': ('collapse',)
        }),
    )

    def get_completion_percentage(self, obj):
        return f"{obj.get_completion_percentage():.1f}%"
    get_completion_percentage.short_description = 'درصد تکمیل'

    def get_responses_count(self, obj):
        return obj.get_responses().count()
    get_responses_count.short_description = 'تعداد پاسخ‌ها'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('survey', 'contributor')

# Contributor is now registered in contributor/admin.py

# Admin classes for backward compatibility (if old models still exist)
try:
    from .models import TextAnswer, ScoreAnswer
    
    @admin.register(TextAnswer)
    class TextAnswerAdmin(admin.ModelAdmin):
        list_display = ('question', 'answer_text_preview', 'created_at', 'is_active')
        search_fields = ('answer_text', 'question__question_text')
        list_filter = ('is_active', 'created_at', 'question__survey')
        readonly_fields = ('created_at', 'updated_at')

        def answer_text_preview(self, obj):
            return obj.answer_text[:50] + '...' if len(obj.answer_text) > 50 else obj.answer_text
        answer_text_preview.short_description = 'پیش‌نمایش پاسخ'

    @admin.register(ScoreAnswer)
    class ScoreAnswerAdmin(admin.ModelAdmin):
        list_display = ('question', 'score', 'created_at', 'is_active')
        list_filter = ('score', 'is_active', 'created_at', 'question__survey')
        readonly_fields = ('created_at', 'updated_at')
        
except ImportError:
    # Old models don't exist anymore, which is fine
    pass

# Custom admin site configuration
admin.site.site_header = "سیستم مدیریت نظرسنجی پیشرفته"
admin.site.site_title = "نظرسنجی"
admin.site.index_title = "پنل مدیریت نظرسنجی"

# Admin site customization
admin.site.site_url = None  # Remove "View Site" link
admin.site.enable_nav_sidebar = True

# Add custom admin actions
def export_survey_data(modeladmin, request, queryset):
    """Export survey data as JSON"""
    # This could be implemented to export survey data
    pass
export_survey_data.short_description = "صادر کردن اطلاعات نظرسنجی"