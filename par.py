from django.shortcuts import render, redirect
from django.contrib import messages
from .models import ScraperProfiles, ScrapedJobs, ScraperStatus # DB Tables
from django_celery_beat.models import PeriodicTask, CrontabSchedule
from .tasks import run_indeed_scraper_task
from .scraper.utils import helper
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .forms import NewProfileForm  # Scraper parameter form
import time
from django.db import IntegrityError


@login_required
def run_indeed_scraper(request):
    """Main function from where the Indeed scraper is triggered."""

    saved_profiles = ScraperProfiles.objects.filter(
        user=request.user
    ).values_list("profile", flat=True)

    old_profile_data = ScraperProfiles.objects.filter(
        user=request.user
    ).last()

    new_profile_form = NewProfileForm()

    if request.method == "POST":

        # ✅ Create / get status for THIS user
        status, _ = ScraperStatus.objects.get_or_create(user=request.user)

        # -----------------------------
        # CREATE PROFILE
        # -----------------------------
        if "create_profile" in request.POST:
            print("Attempt for creating new profile.....")
            new_profile_form = NewProfileForm(request.POST)
            if new_profile_form.is_valid():
                try:
                    new_profile = new_profile_form.save(commit=False)
                    new_profile.user = request.user
                    new_profile.save()
                    return redirect("indeed-scraper-input")
                except IntegrityError:
                    new_profile_form.add_error("profile", "This profile name is already exist.")
                    return render(request, "indeed_scraper/indeed_scraper_input.html", {
                    "profiles": saved_profiles,
                    "form_data": old_profile_data,
                    "new_profile_form": new_profile_form,
                    "show_new_profile_modal": True,
                })
            else:
                return render(request, "indeed_scraper/indeed_scraper_input.html", {
                    "profiles": saved_profiles,
                    "form_data": old_profile_data,
                    "new_profile_form": new_profile_form,
                    "show_new_profile_modal": True,
                })

        # -----------------------------
        # PREVENT MULTIPLE RUNS
        # -----------------------------
        if status.is_running:
            messages.warning(request, "⚙️ Scraper is already running. Please wait...")
            return redirect("indeed-scraper-output")

        # -----------------------------
        # FORM PARAMETERS
        # -----------------------------
        schedule_type = request.POST.get("time_schedule")
        run_times = request.POST.getlist("run_times")
        selected_days = request.POST.getlist("days")
        monthly_dates = request.POST.getlist("monthly_dates")
        interval_unit = request.POST.get("interval_unit")
        interval_value = request.POST.get("interval_value")

        print(schedule_type, run_times, selected_days, monthly_dates, interval_unit, interval_value)

        # -----------------------------
        # RESET STATUS
        # -----------------------------
        status.is_completed = False
        status.completion_message = None
        status.save()

        # -----------------------------
        # SAVE PARAMETERS + CLEAR OLD JOBS FOR THIS USER ONLY
        # -----------------------------
        profile = helper.get_indeed_scraper_form_parameters_and_save_in_db(request)

        ScrapedJobs.objects.filter(user=request.user).delete()  
        

        # -----------------------------
        # RUN CELERY TASK
        # -----------------------------
        try:
            run_indeed_scraper_task.delay(request.user.id, profile)  
            status.is_running = True
            status.save()
            messages.success(request, "Scraper started successfully!")
        except Exception as e:
            status.is_running = False
            status.save()
            messages.error(request, f"Failed to start scraper: {e}")
            return redirect("indeed-scraper-input")

        return redirect("indeed-scraper-output")

    # ------------------------------------
    # GET REQUEST
    # ------------------------------------
    return render(request, "indeed_scraper/indeed_scraper_input.html", {
        "profiles": saved_profiles,
        "form_data": old_profile_data,
        "new_profile_form": new_profile_form,
    })


def indeed_scraper_output(request):
    """ Indeed jobs scraper output renderer for showing live output. """
    time.sleep(0.5)
    
    # ✅  Get max items for THIS user
    form_data = ScraperProfiles.objects.filter(user=request.user).last()
    max_items = form_data.max_items if form_data else None

    # ✅  Retrieve only THIS user's extracted jobs
    extracted_jobs = ScrapedJobs.objects.filter(user=request.user)

    # ✅  Get scraper status for THIS user
    status, _ = ScraperStatus.objects.get_or_create(user=request.user)
    
    context = {
        'max_items': max_items,
        'extracted_jobs': extracted_jobs,
        'scraper_status': status
    }
    return render(request, 'indeed_scraper/indeed_scraper_output.html', context)


def indeed_scraper_review(request):
    """ Indeed jobs scraper review page renderer."""
    return render(request, 'indeed_scraper/indeed_scraper_review.html')

def live_logs(request):
    """ Indeed jobs scraper logs renderer for showing live logs."""
    return render(request, "indeed_scraper/indeed_scraper_logs.html")


def load_profile(request):
    """Load a specific profile's data for the current user."""
    profile_name = request.GET.get('profile')
    
    try:
        profile = ScraperProfiles.objects.get(
            user=request.user,  # ✅ Only load THIS user's profile
            profile=profile_name
        )
        
        return JsonResponse({
            'about_me': profile.about_me,
            'job_urls': profile.job_urls,
            'ignore_companies': profile.ignore_companies,
            'gsheet_url': profile.gsheet_url,
            'concurrent_size': profile.concurrent_size,
            'matching_percent': profile.matching_percent,
            'per_company': profile.per_company,
            'max_items': profile.max_items,
        })
    except ScraperProfiles.DoesNotExist:
        return JsonResponse({'error': 'Profile not found'}, status=404)