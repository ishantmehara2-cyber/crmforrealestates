from django.db import models

class DashboardStats(models.Model):
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, null=True, blank=True, related_name='dashboard_stats')
    date = models.DateField()
    total_sale_persons = models.IntegerField()
    total_campaigns = models.IntegerField()
    total_topics = models.IntegerField()
    total_leads = models.IntegerField()
    total_lead_value = models.BigIntegerField()
    total_lead_proposals = models.IntegerField()
    status_counts = models.JSONField(default=dict)  # {"Pending": 10, "Followup": 5}