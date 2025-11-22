from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from .models import ScraperSchedule
from .utils import ScheduleManager
from . import logger_setup
import os
from django_celery_beat.models import CrontabSchedule, IntervalSchedule, PeriodicTask

current_dir = os.getcwd()

logger = logger_setup.setup_logger(current_dir,"form.log")

def schedule_form_view(request):
    return render(request, 'scheduler/schedule_form.html')


@require_http_methods(["POST"])
def create_schedule(request):
    """
    Handle form submission to create a new schedule
    
    Expected POST data:
    - time_schedule: 'daily', 'weekly', 'monthly', or 'custom'
    - run_times[]: List of times (e.g., ['09:00', '14:30'])
    - days[]: List of days (for weekly)
    - monthly_dates[]: List of dates (for monthly)
    - interval_value: Number (for custom)
    - interval_unit: 'minutes', 'hours', or 'days' (for custom)
    """
    try:
        # Get form data
        schedule_type = request.POST.get('time_schedule')
        # Get toggle schedule value
        schedule_enabled = request.POST.get('schedule_enabled', 'false')
        is_scheduled = schedule_enabled == 'true'
        
        if not schedule_type:
            logger.info("Please select a schedule type")
            return redirect('schedule_form')
        
        # Get run times (multiple values)
        run_times = request.POST.getlist('run_times')
        
        # Create schedule instance
        schedule = ScraperSchedule(
            name=f"Scraper Schedule - {schedule_type}",
            is_active = is_scheduled,
            schedule_type=schedule_type,
            run_times=run_times,
        )
        
        # Handle weekly schedule
        if schedule_type == 'weekly':
            days = request.POST.getlist('days')
            logger.info(days)
            schedule.days_of_week = days
        
        # Handle monthly schedule
        elif schedule_type == 'monthly':
            dates = request.POST.getlist('monthly_dates')
            schedule.monthly_dates = [int(d) for d in dates]
        
        # Handle custom interval
        elif schedule_type == 'custom':
            interval_value = request.POST.get('interval_value')
            interval_unit = request.POST.get('interval_unit')
            schedule.interval_value = int(interval_value)
            schedule.interval_unit = interval_unit
            logger.info(interval_value)
            logger.info(interval_unit)
        
        # Delate all schedule row remain only the latest one.
        ScraperSchedule.objects.all().delete()
        CrontabSchedule.objects.all().delete()
        IntervalSchedule.objects.all().delete()
        PeriodicTask.objects.all().delete()

        logger.info("All objs deleted from ScraperSchedule model.")
        
        # Validate and save
        schedule.full_clean()
        schedule.save()
        
        # Create Celery Beat schedule
        ScheduleManager.create_schedule(schedule)
        
        messages.success(request, f"Schedule created successfully! ID: {schedule.id}")
        return redirect('schedule_form')
        
    except Exception as e:
        logger.error(f"Error creating schedule: {str(e)}")
        return redirect('schedule_form')
