from django_cron import CronJobBase, Schedule
from django.utils.timezone import now, timedelta
from dashboard.models import Assignment
from django.core.mail import send_mail

class LeadReminderCron(CronJobBase):
    RUN_EVERY_MINS = 60
    schedule = Schedule(run_every_mins=RUN_EVERY_MINS)
    code = 'dashboard.lead_reminder'

    def do(self):
        due = Assignment.objects.filter(is_active=True, assign_ts__lte=now() - timedelta(days=2))
        for a in due:
            user = a.assign_to
            if user and user.Email:
                send_mail(
                    'Lead Follow-Up Reminder',
                    f'Remind: Follow up for {a.alpha_data.CompanyName}',
                    'mayurthorve6@gmail.com', [user.Email]
                )