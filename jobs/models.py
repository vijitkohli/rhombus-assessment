from django.db import models


class Job(models.Model):
  uploaded_file = models.FileField(upload_to='uploads/')
  nl_prompt = models.TextField()
  target_columns = models.TextField()
  replacement_value = models.TextField()

  STATUS_CHOICES = [
    ('QUEUED', 'Queued'),
    ('RUNNING', 'Running'),
    ('SUCCESS', 'Success'),
    ('FAILED', 'Failed'),
    ('CANCELLED', 'Cancelled'),
    ]
  status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='QUEUED')

  # Percentage 0-100, shown as the progress bar.
  progress = models.PositiveSmallIntegerField(default=0)
  # Shown to the user when a job fails.
  error_message = models.TextField(blank=True, default='')
  # Set to True to ask a running job to stop.
  cancel_requested = models.BooleanField(default=False)

  result_file = models.FileField(upload_to='results/', blank=True, null=True)

  created_at = models.DateTimeField(auto_now_add=True)
  updated_at = models.DateTimeField(auto_now=True)
  
