from django.db import models
from django.utils import timezone
from datetime import timedelta

class OTPVerification(models.Model):
    phone_number = models.CharField(max_length=11, verbose_name='شماره تلفن')
    otp_code = models.CharField(max_length=6, verbose_name='کد تایید')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    expires_at = models.DateTimeField(verbose_name='تاریخ انقضا')
    is_verified = models.BooleanField(default=False, verbose_name='تایید شده')
    attempts = models.IntegerField(default=0, verbose_name='تعداد تلاش')
    
    class Meta:
        verbose_name = 'تایید کد OTP'
        verbose_name_plural = 'تایید کدهای OTP'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.phone_number} - {self.otp_code} - {'تایید شده' if self.is_verified else 'در انتظار'}"
    
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=10)  # 10 minutes expiry
        super().save(*args, **kwargs)

class DeviceInfo(models.Model):
    name = models.CharField(max_length=100, verbose_name='نام دستگاه')
    device_type = models.CharField(max_length=100, verbose_name='نوع دستگاه')
    os_name = models.CharField(max_length=100, verbose_name='نسخه سیستم‌عامل')
    browser_name = models.CharField(max_length=100, verbose_name='نام مرورگر')
    device_id = models.CharField(max_length=100, verbose_name='شناسه دستگاه')
    ip_address = models.GenericIPAddressField(verbose_name='آدرس IP')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')

    class Meta:
        verbose_name = 'اطلاعات دستگاه'
        verbose_name_plural = 'اطلاعات دستگاه‌ها'

    def __str__(self):
        return f"{self.name} - {self.device_type} - {self.os_name} - {self.browser_name} - {self.device_id} - {self.ip_address}"


class Contributor(models.Model):
    phone_number = models.CharField(max_length=11, verbose_name='شماره تلفن')
    device_info = models.OneToOneField(DeviceInfo, on_delete=models.CASCADE, verbose_name='اطلاعات دستگاه')
    is_phone_verified = models.BooleanField(default=False, verbose_name='شماره تایید شده')
    verified_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ تایید')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')

    class Meta:
        verbose_name = 'مشارکت‌کننده'
        verbose_name_plural = 'مشارکت‌کنندگان'

    def __str__(self):
        return f"{self.phone_number}"
