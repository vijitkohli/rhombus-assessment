"""Background task that runs the whole replacement pipeline.

A job goes QUEUED -> RUNNING -> SUCCESS / FAILED / CANCELLED. The task gets
the regex from the LLM, runs the Spark replacement, and saves progress and
the result back to the Job row so the API can report it.
"""

import os

from celery import shared_task
from django.conf import settings

from .llm import RegexValidationError, get_regex
from .models import Job
from .spark_engine import ReplacementCancelled, run_replacement


class JobCancelled(Exception):
    """Raised when we notice the job was cancelled before Spark started."""


def parse_columns(raw):
    """target_columns is stored as a comma-separated string."""
    return [c.strip() for c in raw.split(',') if c.strip()]


@shared_task(bind=True, max_retries=3)
def process_job(self, job_id):
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return

    def is_cancelled():
        # Re-read just the flag so a cancel during the run is picked up.
        job.refresh_from_db(fields=['cancel_requested'])
        return job.cancel_requested

    def check_cancel():
        if is_cancelled():
            raise JobCancelled

    def set_progress(pct):
        job.progress = pct
        job.save(update_fields=['progress', 'updated_at'])

    job.status = 'RUNNING'
    job.progress = 0
    job.error_message = ''
    job.save(update_fields=['status', 'progress', 'error_message', 'updated_at'])

    try:
        check_cancel()

        # Ask the LLM for the regex (cached, so usually one call per prompt).
        pattern = get_regex(job.nl_prompt)
        set_progress(5)

        # Run the Spark replacement.
        columns = parse_columns(job.target_columns)
        output_dir = os.path.join(settings.MEDIA_ROOT, 'results', f'job_{job.id}')
        os.makedirs(output_dir, exist_ok=True)

        result = run_replacement(
            input_path=job.uploaded_file.path,
            target_columns=columns,
            pattern=pattern,
            replacement=job.replacement_value,
            output_dir=output_dir,
            progress_cb=set_progress,
            cancel_check=is_cancelled,
        )

        # Save where the result was written (relative to MEDIA_ROOT).
        rel_path = os.path.relpath(result['result_path'], settings.MEDIA_ROOT)
        job.result_file.name = rel_path
        job.status = 'SUCCESS'
        job.progress = 100
        job.save(update_fields=['result_file', 'status', 'progress', 'updated_at'])

    except (JobCancelled, ReplacementCancelled):
        job.refresh_from_db()
        job.status = 'CANCELLED'
        job.save(update_fields=['status', 'updated_at'])

    except (RegexValidationError, ValueError) as exc:
        # These won't be fixed by retrying, so fail straight away.
        job.status = 'FAILED'
        job.error_message = str(exc)
        job.save(update_fields=['status', 'error_message', 'updated_at'])

    except Exception as exc:
        # Might be a temporary problem - retry a few times with backoff.
        if self.request.retries < self.max_retries:
            countdown = 2 ** self.request.retries  # 1s, 2s, 4s
            raise self.retry(exc=exc, countdown=countdown)
        job.status = 'FAILED'
        job.error_message = f'Failed after retries: {exc}'
        job.save(update_fields=['status', 'error_message', 'updated_at'])
