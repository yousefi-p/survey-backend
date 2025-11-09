from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import random

from survey.models import (
    Survey, QuestionSection, Question, QuestionOption, 
    UserResponse, SurveyResponse
)
from contributor.models import Contributor, DeviceInfo


class Command(BaseCommand):
    help = 'Populate database with bulk survey test data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--contributors', 
            type=int, 
            default=50, 
            help='Number of contributors to create'
        )
        parser.add_argument(
            '--clear', 
            action='store_true', 
            help='Clear existing data before populating'
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            UserResponse.objects.all().delete()
            SurveyResponse.objects.all().delete()
            Contributor.objects.all().delete()
            DeviceInfo.objects.all().delete()
            QuestionOption.objects.all().delete()
            Question.objects.all().delete()
            QuestionSection.objects.all().delete()
            Survey.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Existing data cleared'))

        # Create surveys
        self.create_surveys()
        
        # Create contributors
        num_contributors = options['contributors']
        self.create_contributors(num_contributors)
        
        # Create survey responses
        self.create_survey_responses()
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully populated database with test data')
        )

    def create_surveys(self):
        """Create sample surveys with questions"""
        self.stdout.write('Creating surveys...')
        
        # Survey 1: رضایت از خدمات
        survey1 = Survey.objects.create(
            title='نظرسنجی رضایت از خدمات',
            description='این نظرسنجی به منظور بررسی میزان رضایت شما از خدمات ارائه شده طراحی شده است.',
            is_active=True
        )
        
        section1_1 = QuestionSection.objects.create(
            survey=survey1,
            title='اطلاعات عمومی',
            description='لطفا اطلاعات عمومی خود را وارد کنید'
        )
        
        section1_2 = QuestionSection.objects.create(
            survey=survey1,
            title='ارزیابی خدمات',
            description='لطفا خدمات ارائه شده را ارزیابی کنید'
        )
        
        # Questions for Survey 1
        # Text question
        q1 = Question.objects.create(
            survey=survey1,
            section=section1_1,
            question_type='text',
            question_text='نظرتان در مورد کیفیت خدمات چیست؟',
            question_order=1
        )
        
        # Single choice question
        q2 = Question.objects.create(
            survey=survey1,
            section=section1_2,
            question_type='single_choice',
            question_text='چطور از خدمات ما باخبر شدید؟',
            question_order=2
        )
        
        # Options for single choice
        QuestionOption.objects.bulk_create([
            QuestionOption(question=q2, option_text='شبکه‌های اجتماعی', option_order=1),
            QuestionOption(question=q2, option_text='تبلیغات', option_order=2),
            QuestionOption(question=q2, option_text='معرفی دوستان', option_order=3),
            QuestionOption(question=q2, option_text='جستجو در اینترنت', option_order=4),
        ])
        
        # Multiple choice question
        q3 = Question.objects.create(
            survey=survey1,
            section=section1_2,
            question_type='multiple_choice',
            question_text='کدام خدمات برایتان مهم است؟ (چند گزینه انتخاب کنید)',
            question_order=3
        )
        
        # Options for multiple choice
        QuestionOption.objects.bulk_create([
            QuestionOption(question=q3, option_text='پشتیبانی ۲۴ ساعته', option_order=1),
            QuestionOption(question=q3, option_text='قیمت مناسب', option_order=2),
            QuestionOption(question=q3, option_text='کیفیت بالا', option_order=3),
            QuestionOption(question=q3, option_text='سرعت ارائه خدمات', option_order=4),
            QuestionOption(question=q3, option_text='امنیت', option_order=5),
        ])
        
        # Score questions
        q4 = Question.objects.create(
            survey=survey1,
            section=section1_2,
            question_type='score',
            question_text='کیفیت خدمات را چقدر ارزیابی می‌کنید؟',
            question_order=4,
            help_text='از ۱ تا ۱۰ امتیاز دهید'
        )
        
        q5 = Question.objects.create(
            survey=survey1,
            section=section1_2,
            question_type='score',
            question_text='احتمال معرفی ما به دوستان چقدر است؟',
            question_order=5,
            help_text='از ۱ تا ۱۰ امتیاز دهید'
        )
        
        # Survey 2: نظرسنجی محصول
        survey2 = Survey.objects.create(
            title='نظرسنجی راجع به محصول',
            description='نظرات شما در مورد محصول جدید ما برای ما مهم است.',
            is_active=True
        )
        
        section2_1 = QuestionSection.objects.create(
            survey=survey2,
            title='تجربه استفاده',
            description='تجربه‌تان از استفاده محصول'
        )
        
        # Questions for Survey 2
        q6 = Question.objects.create(
            survey=survey2,
            section=section2_1,
            question_type='single_choice',
            question_text='چند وقت است از محصول ما استفاده می‌کنید؟',
            question_order=1
        )
        
        QuestionOption.objects.bulk_create([
            QuestionOption(question=q6, option_text='کمتر از یک ماه', option_order=1),
            QuestionOption(question=q6, option_text='۱ تا ۳ ماه', option_order=2),
            QuestionOption(question=q6, option_text='۳ تا ۶ ماه', option_order=3),
            QuestionOption(question=q6, option_text='بیش از ۶ ماه', option_order=4),
        ])
        
        q7 = Question.objects.create(
            survey=survey2,
            section=section2_1,
            question_type='score',
            question_text='رضایت کلی شما از محصول چقدر است؟',
            question_order=2
        )
        
        q8 = Question.objects.create(
            survey=survey2,
            section=section2_1,
            question_type='text',
            question_text='پیشنهاد شما برای بهبود محصول چیست؟',
            question_order=3
        )

        self.stdout.write(self.style.SUCCESS('Created 2 surveys with questions'))

    def create_contributors(self, count):
        """Create sample contributors"""
        self.stdout.write(f'Creating {count} contributors...')
        
        device_types = ['Mobile', 'Desktop', 'Tablet']
        os_names = ['Android 12', 'iOS 15', 'Windows 11', 'macOS 12', 'Linux Ubuntu']
        browsers = ['Chrome', 'Firefox', 'Safari', 'Edge', 'Opera']
        
        contributors = []
        device_infos = []
        
        for i in range(count):
            # Create device info
            device_info = DeviceInfo(
                name=f'Device-{i+1}',
                device_type=random.choice(device_types),
                os_name=random.choice(os_names),
                browser_name=random.choice(browsers),
                device_id=f'device_{i+1:04d}',
                ip_address=f'192.168.1.{random.randint(1, 254)}'
            )
            device_infos.append(device_info)
        
        DeviceInfo.objects.bulk_create(device_infos)
        
        # Get created device infos
        created_devices = DeviceInfo.objects.order_by('-id')[:count]
        
        for i, device in enumerate(created_devices):
            phone = f'0933{random.randint(1000000, 9999999):07d}'
            contributor = Contributor(
                phone_number=phone,
                device_info=device,
                is_phone_verified=True,
                verified_at=timezone.now() - timedelta(days=random.randint(1, 30))
            )
            contributors.append(contributor)
        
        Contributor.objects.bulk_create(contributors)
        self.stdout.write(self.style.SUCCESS(f'Created {count} contributors'))

    def create_survey_responses(self):
        """Create sample survey responses"""
        self.stdout.write('Creating survey responses...')
        
        surveys = Survey.objects.all()
        contributors = Contributor.objects.all()
        
        # Sample text responses
        text_responses = [
            'خدمات بسیار عالی و مناسب است',
            'قیمت کمی زیاد است اما کیفیت خوب است',
            'پشتیبانی خوب دارید',
            'سایت شما کند است',
            'از خدمات راضی هستم',
            'باید سرعت بیشتری داشته باشد',
            'کیفیت عالی دارد',
            'قیمت مناسب و خدمات خوب',
            'پیشنهاد می‌کنم به دوستان',
            'تجربه خوبی داشتم',
            'نیاز به بهبود دارد',
            'خدمات کاملاً رضایت‌بخش است',
        ]
        
        product_suggestions = [
            'رابط کاربری را بهتر کنید',
            'قیمت را کاهش دهید',
            'ویژگی‌های بیشتری اضافه کنید',
            'سرعت را بالا ببرید',
            'پشتیبانی ۲۴ ساعته داشته باشید',
            'اپلیکیشن موبایل بسازید',
            'آموزش بیشتری ارائه دهید',
            'گزارش‌گیری بهتری داشته باشید',
        ]
        
        response_count = 0
        
        for survey in surveys:
            # Each survey gets responses from 60-80% of contributors
            sample_size = int(len(contributors) * random.uniform(0.6, 0.8))
            sample_contributors = random.sample(list(contributors), sample_size)
            
            questions = Question.objects.filter(survey=survey).order_by('question_order')
            
            for contributor in sample_contributors:
                # Create survey response record
                survey_response = SurveyResponse.objects.create(
                    survey=survey,
                    contributor=contributor,
                    started_at=timezone.now() - timedelta(days=random.randint(1, 30)),
                    is_completed=random.choice([True, True, True, False]),  # 75% completion rate
                    is_verified=True,
                    verified_at=timezone.now()
                )
                
                if survey_response.is_completed:
                    survey_response.completed_at = survey_response.started_at + timedelta(minutes=random.randint(2, 15))
                    survey_response.save()
                
                # Create individual question responses
                for question in questions:
                    # 90% chance of answering each question if survey is completed
                    # 50% chance if not completed
                    answer_probability = 0.9 if survey_response.is_completed else 0.5
                    
                    if random.random() < answer_probability:
                        user_response = UserResponse(
                            contributor=contributor,
                            question=question
                        )
                        
                        if question.question_type == 'text':
                            if 'پیشنهاد' in question.question_text or 'بهبود' in question.question_text:
                                user_response.text_response = random.choice(product_suggestions)
                            else:
                                user_response.text_response = random.choice(text_responses)
                        
                        elif question.question_type == 'score':
                            # Realistic score distribution (more 6-9, fewer 1-3)
                            weights = [1, 2, 3, 5, 8, 12, 15, 20, 18, 16]  # for scores 1-10
                            user_response.score_response = random.choices(range(1, 11), weights=weights)[0]
                        
                        elif question.question_type == 'single_choice':
                            options = list(question.options.all())
                            if options:
                                user_response.selected_option = random.choice(options)
                        
                        user_response.save()
                        
                        if question.question_type == 'multiple_choice':
                            options = list(question.options.all())
                            if options:
                                # Select 1-3 options randomly
                                num_selections = random.randint(1, min(3, len(options)))
                                selected_options = random.sample(options, num_selections)
                                user_response.selected_options.set(selected_options)
                        
                        response_count += 1
        
        self.stdout.write(self.style.SUCCESS(f'Created {response_count} user responses'))