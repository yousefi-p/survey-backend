from django.core.management.base import BaseCommand
from django.test import Client

class Command(BaseCommand):
    help = 'Test reports functionality'

    def handle(self, *args, **options):
        client = Client()
        
        # Test dashboard
        self.stdout.write('Testing reports dashboard...')
        response = client.get('/reports/')
        if response.status_code == 200:
            self.stdout.write(self.style.SUCCESS('✓ Dashboard is working'))
        else:
            self.stdout.write(self.style.ERROR(f'❌ Dashboard error: {response.status_code}'))
        
        # Test survey reports
        from survey.models import Survey
        surveys = Survey.objects.all()
        
        for survey in surveys:
            self.stdout.write(f'Testing report for: {survey.title}')
            response = client.get(f'/reports/survey/{survey.id}/')
            if response.status_code == 200:
                self.stdout.write(self.style.SUCCESS(f'✓ Survey {survey.id} report working'))
            else:
                self.stdout.write(self.style.ERROR(f'❌ Survey {survey.id} report error: {response.status_code}'))
        
        self.stdout.write(self.style.SUCCESS('Reports testing completed!'))