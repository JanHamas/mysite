from django.urls import path
from . import views

urlpatterns = [
    path('', views.schedule_form_view, name="schedule_form"),
    path('schedule/create/', views.create_schedule, name='create_schedule')

]