# Generated migration for improved survey models
# Run this after backing up your data

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('survey', '0001_initial'),  # Adjust this to your latest migration
        ('contributor', '0001_initial'),
    ]

    operations = [
        # Add new fields to existing Question model
        migrations.AddField(
            model_name='question',
            name='is_required',
            field=models.BooleanField(default=True, verbose_name='اجباری'),
        ),
        migrations.AddField(
            model_name='question',
            name='help_text',
            field=models.TextField(blank=True, null=True, verbose_name='متن راهنما'),
        ),
        migrations.AddField(
            model_name='question',
            name='question_order',
            field=models.PositiveIntegerField(default=1, verbose_name='ترتیب سوال'),
        ),

        # Create QuestionOption model
        migrations.CreateModel(
            name='QuestionOption',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('option_text', models.CharField(max_length=500, verbose_name='متن گزینه')),
                ('option_order', models.PositiveIntegerField(default=1, verbose_name='ترتیب گزینه')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')),
                ('question', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='options', to='survey.question', verbose_name='سوال')),
            ],
            options={
                'verbose_name': 'گزینه سوال',
                'verbose_name_plural': 'گزینه‌های سوال',
                'ordering': ['option_order'],
            },
        ),

        # Create UserResponse model
        migrations.CreateModel(
            name='UserResponse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text_response', models.TextField(blank=True, null=True, verbose_name='پاسخ متنی')),
                ('score_response', models.IntegerField(blank=True, choices=[(1, '1'), (2, '2'), (3, '3'), (4, '4'), (5, '5'), (6, '6'), (7, '7'), (8, '8'), (9, '9'), (10, '10')], null=True, verbose_name='امتیاز')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')),
                ('contributor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='contributor.contributor', verbose_name='مشارکت‌کننده')),
                ('question', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='survey.question', verbose_name='سوال')),
                ('selected_option', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='single_selections', to='survey.questionoption', verbose_name='گزینه انتخاب شده')),
                ('selected_options', models.ManyToManyField(blank=True, related_name='multiple_selections', to='survey.questionoption', verbose_name='گزینه‌های انتخاب شده')),
            ],
            options={
                'verbose_name': 'پاسخ کاربر',
                'verbose_name_plural': 'پاسخ‌های کاربران',
            },
        ),

        # Create SurveyResponse model
        migrations.CreateModel(
            name='SurveyResponse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('started_at', models.DateTimeField(auto_now_add=True, verbose_name='شروع پاسخ‌گویی')),
                ('completed_at', models.DateTimeField(blank=True, null=True, verbose_name='تکمیل پاسخ‌گویی')),
                ('is_completed', models.BooleanField(default=False, verbose_name='تکمیل شده')),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True, verbose_name='آدرس IP')),
                ('user_agent', models.TextField(blank=True, null=True, verbose_name='مرورگر کاربر')),
                ('contributor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='contributor.contributor', verbose_name='مشارکت‌کننده')),
                ('survey', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='survey.survey', verbose_name='نظرسنجی')),
            ],
            options={
                'verbose_name': 'پاسخ نظرسنجی',
                'verbose_name_plural': 'پاسخ‌های نظرسنجی',
            },
        ),

        # Add unique constraints
        migrations.AlterUniqueTogether(
            name='questionoption',
            unique_together={('question', 'option_order')},
        ),
        migrations.AlterUniqueTogether(
            name='userresponse',
            unique_together={('contributor', 'question')},
        ),
        migrations.AlterUniqueTogether(
            name='surveyresponse',
            unique_together={('survey', 'contributor')},
        ),

        # Update Question model ordering
        migrations.AlterModelOptions(
            name='question',
            options={'ordering': ['question_order'], 'verbose_name': 'سوال', 'verbose_name_plural': 'سوالات'},
        ),
    ]