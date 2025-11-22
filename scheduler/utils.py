from django_celery_beat.models import PeriodicTask, CrontabSchedule, IntervalSchedule
from django.utils import timezone
import json
import logging

logger = logging.getLogger(__name__)

class ScheduleManager:
    """Manages Celery Beat periodic tasks based on ScraperSchedule configuration"""
    
    @staticmethod
    def create_schedule(scraper_schedule):
        """
        Create a Celery Beat periodic task from ScraperSchedule model
        
        Args:
            scraper_schedule: ScraperSchedule model instance
            
        Returns:
            PeriodicTask instance
        """
        
        

        schedule_type = scraper_schedule.schedule_type
               
        # Delete existing schedule if it exists
        if scraper_schedule.celery_schedule_id:
            ScheduleManager.delete_schedule(scraper_schedule.celery_schedule_id)
        
        # Create schedule based on type
        if schedule_type == 'daily':
            return ScheduleManager._create_daily_schedule(scraper_schedule)
        elif schedule_type == 'weekly':
            return ScheduleManager._create_weekly_schedule(scraper_schedule)
        elif schedule_type == 'monthly':
            return ScheduleManager._create_monthly_schedule(scraper_schedule)
        elif schedule_type == 'custom':
            return ScheduleManager._create_custom_schedule(scraper_schedule)
    
    @staticmethod
    def _create_daily_schedule(scraper_schedule):
        """Create daily schedule for multiple times"""
        tasks = []

        
        for time in scraper_schedule.run_times:
            hour, minute = time.split(':')
            
            # Create crontab schedule (every day at specific time)
            crontab, _ = CrontabSchedule.objects.get_or_create(
                minute=minute,
                hour=hour,
                day_of_week='*',
                day_of_month='*',
                month_of_year='*',
            )
            
            # Create periodic task
            task = PeriodicTask.objects.create(
                crontab=crontab,
                name=f"{scraper_schedule.name}_daily_{time}",
                task='scraper_task',
                args=json.dumps([scraper_schedule.id, scraper_schedule.name]),
                enabled=scraper_schedule.is_active,
            )
            tasks.append(task)
        
        # Store first task ID as reference
        if tasks:
            scraper_schedule.celery_schedule_id = tasks[0].id
            scraper_schedule.save()
        
        logger.info(f"Created {len(tasks)} daily schedules for: {scraper_schedule.name}")
        return tasks[0] if tasks else None
    
    @staticmethod
    def _create_weekly_schedule(scraper_schedule):
        """Create weekly schedule for specific days and times"""
        tasks = []
        
        # Convert day names to crontab format (0=Sunday, 1=Monday, etc.)
        day_mapping = {
            'sunday': '0', 'monday': '1', 'tuesday': '2',
            'wednesday': '3', 'thursday': '4', 'friday': '5', 'saturday': '6'
        }
        
        days = ','.join([day_mapping[day] for day in scraper_schedule.days_of_week])
        
        for time in scraper_schedule.run_times:
            hour, minute = time.split(':')
            
            # Create crontab schedule
            crontab, _ = CrontabSchedule.objects.get_or_create(
                minute=minute,
                hour=hour,
                day_of_week=days,
                day_of_month='*',
                month_of_year='*',
            )
            
            task = PeriodicTask.objects.create(
                crontab=crontab,
                name=f"{scraper_schedule.name}_weekly_{time}",
                task='scraper_task',
                args=json.dumps([scraper_schedule.id, scraper_schedule.name]),
                enabled=scraper_schedule.is_active,
            )
            tasks.append(task)
        
        if tasks:
            scraper_schedule.celery_schedule_id = tasks[0].id
            scraper_schedule.save()
        
        logger.info(f"Created {len(tasks)} weekly schedules for: {scraper_schedule.name}")
        return tasks[0] if tasks else None
    
    @staticmethod
    def _create_monthly_schedule(scraper_schedule):
        """Create monthly schedule for specific dates and times"""
        tasks = []
        
        dates = ','.join([str(d) for d in scraper_schedule.monthly_dates])
        
        for time in scraper_schedule.run_times:
            hour, minute = time.split(':')
            
            crontab, _ = CrontabSchedule.objects.get_or_create(
                minute=minute,
                hour=hour,
                day_of_week='*',
                day_of_month=dates,
                month_of_year='*',
            )
            
            task = PeriodicTask.objects.create(
                crontab=crontab,
                name=f"{scraper_schedule.name}_monthly_{time}",
                task='scraper_task',
                args=json.dumps([scraper_schedule.id, scraper_schedule.name]),
                enabled=scraper_schedule.is_active,
            )
            tasks.append(task)
        
        if tasks:
            scraper_schedule.celery_schedule_id = tasks[0].id
            scraper_schedule.save()
        
        logger.info(f"Created {len(tasks)} monthly schedules for: {scraper_schedule.name}")
        return tasks[0] if tasks else None
    
    @staticmethod
    def _create_custom_schedule(scraper_schedule):
        """Create custom interval schedule"""
        # Create interval schedule
        interval, _ = IntervalSchedule.objects.get_or_create(
            every=scraper_schedule.interval_value,
            period=scraper_schedule.interval_unit,
        )
        
        task = PeriodicTask.objects.create(
            interval=interval,
            name=f"{scraper_schedule.name}_custom",
            task='scraper_task',
            args=json.dumps([scraper_schedule.id, scraper_schedule.name]),
            enabled=scraper_schedule.is_active,
        )
        
        scraper_schedule.celery_schedule_id = task.id
        scraper_schedule.save()
        
        logger.info(f"Created custom schedule for: {scraper_schedule.name}")
        return task
    
    @staticmethod
    def delete_schedule(task_id):
        """Delete a periodic task by ID"""
        try:
            task = PeriodicTask.objects.get(id=task_id)
            task.delete()
            logger.info(f"Deleted schedule with ID: {task_id}")
        except PeriodicTask.DoesNotExist:
            logger.warning(f"Task with ID {task_id} not found")
    
    @staticmethod
    def update_schedule(scraper_schedule):
        """Update existing schedule"""
        # Delete old and create new
        if scraper_schedule.celery_schedule_id:
            ScheduleManager.delete_schedule(scraper_schedule.celery_schedule_id)
        return ScheduleManager.create_schedule(scraper_schedule)

  