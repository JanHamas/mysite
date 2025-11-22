from django.db import models
from django.core.exceptions import ValidationError


class ScraperSchedule(models.Model):
    """
    Model to store scraper scheduling configurations from user frontend form.
    """

    SCHEDULE_TYPES = [
        ('daily', 'Daily at specific times'),
        ('weekly', 'Weekly on specific days'),
        ('monthly', 'Monthly on specific dates'),
        ('custom', 'Custom interval')  # Fixed: 'custome' → 'custom'
    ]

    INTERVAL_UNITS = [
        ('minutes', 'Minutes'),
        ('hours', 'Hours'),  # Fixed: 'Hourse' → 'Hours'
        ('days', 'Days')
    ]

    # Basic Information
    name = models.CharField(
        max_length=225, 
        help_text="Schedule name for identification"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Enable/disable this schedule"
    )
    
    # Schedule type
    schedule_type = models.CharField(
        max_length=20,
        choices=SCHEDULE_TYPES,
        help_text="Type of schedule (daily, weekly, monthly, custom)"
    )

    # Time configurations for (daily/weekly/monthly)
    run_times = models.JSONField(
        default=list,
        blank=True,
        help_text="List of times to run (e.g, ['9:00'], ['12:00'])"
    )

    # Weekly configurations
    days_of_week = models.JSONField(
        default=list,
        blank=True,
        help_text="List of days for weekly schedule (e.g, ['Monday', 'Wednesday'])"
    )

    # Monthly configurations
    monthly_dates = models.JSONField(
        default=list,
        blank=True,
        help_text="List of dates for monthly schedule (e.g, [10, 14, 30])"
    )

    # Custom interval configurations
    interval_value = models.IntegerField(
        null=True,
        blank=True,
        help_text="Interval value for custom schedule." 
    )

    # Interval units
    interval_unit = models.CharField(
        max_length=20,
        choices=INTERVAL_UNITS,
        blank=True,
        help_text="Unit for interval (minutes, hours, days)"
    )

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)  # Fixed: should be auto_now, not auto_now_add
    last_run = models.DateTimeField(null=True, blank=True)

    # Link to celery beat schedule
    celery_schedule_id = models.IntegerField(
        null=True,
        blank=True,
        help_text="Reference to django_celery_beat PeriodicTask ID"  # Fixed: 'PeriodTask' → 'PeriodicTask'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Scraper Schedule"
        verbose_name_plural = "Scraper Schedules"  # Fixed: should be plural

    def __str__(self):
        return f"{self.name} ({self.schedule_type})"
    
    def clean(self):
        """ Validate schedule configuration. """
        super().clean()  # Always call parent clean()
        
        if self.schedule_type == 'weekly' and not self.days_of_week:
            raise ValidationError("Weekly schedule requires at least one day.")
        
        if self.schedule_type == 'monthly' and not self.monthly_dates:
            raise ValidationError("Monthly schedule requires at least one date selected.")
        
        if self.schedule_type == 'custom':
            if not self.interval_value or self.interval_value <= 0:
                raise ValidationError({
                    'interval_value': 'Custom schedule requires a valid interval value greater than 0.'
                })
            if not self.interval_unit:
                raise ValidationError({
                    'interval_unit': 'Custom schedule requires an interval unit.'
                })