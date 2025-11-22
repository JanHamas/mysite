from django.contrib import admin
from .models import ScraperSchedule

@admin.register(ScraperSchedule)
class ScraperAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active' , 'schedule_type')  # Display specific field
    
