import os
import shutil

import pandas as pd
from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Job
from .serializer import JobSerializer
from .spark_engine import ROW_ID_COL
from .tasks import process_job

MAX_PAGE_SIZE = 200


@api_view(['GET', 'POST'])
def jobs_collection(request):
    # GET lists all jobs (newest first) for the history sidebar.
    if request.method == 'GET':
        jobs = Job.objects.order_by('-created_at')
        return Response(JobSerializer(jobs, many=True).data)

    # POST creates a job and hands it to a worker, then returns right away
    # so the request doesn't block on the processing.
    serializer = JobSerializer(data=request.data)
    if serializer.is_valid():
        job = serializer.save()
        process_job.delay(job.id)
        return Response({'job_id': job.id}, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def get_job(request, job_id):
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
    serializer = JobSerializer(job)
    return Response(serializer.data)


@api_view(['POST'])
def reset_all(request):
    """Delete every job and its result/upload files (used by the reset button)."""
    count = Job.objects.count()
    Job.objects.all().delete()
    for sub in ('results', 'uploads'):
        shutil.rmtree(os.path.join(settings.MEDIA_ROOT, sub), ignore_errors=True)
    return Response({'deleted': count})


@api_view(['POST'])
def peek_columns(request):
    """Return the column names of an uploaded file.

    Only reads the header row so the frontend can show the columns to pick
    before creating a job.
    """
    upload = request.FILES.get('file')
    if upload is None:
        return Response({'error': 'No file provided.'},
                        status=status.HTTP_400_BAD_REQUEST)
    try:
        name = upload.name.lower()
        if name.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(upload, nrows=0)
        else:
            df = pd.read_csv(upload, nrows=0)
    except Exception as exc:
        return Response({'error': f'Could not read file: {exc}'},
                        status=status.HTTP_400_BAD_REQUEST)
    return Response({'columns': list(df.columns)})


@api_view(['POST'])
def cancel_job(request, job_id):
    """Ask a running job to stop. The task checks this flag and stops itself."""
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

    if job.status in ('SUCCESS', 'FAILED', 'CANCELLED'):
        return Response(
            {'error': f'Job already {job.status}, cannot cancel.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    job.cancel_requested = True
    job.save(update_fields=['cancel_requested', 'updated_at'])
    return Response({'job_id': job.id, 'cancel_requested': True})


@api_view(['GET'])
def get_result(request, job_id):
    """Return one page of the processed result.

    Rows are sorted by the row-id we added at read time so the order matches
    the original file, and that id is hidden from the response.
    """
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

    if job.status != 'SUCCESS':
        return Response(
            {'error': f'Result not ready (status {job.status}).', 'status': job.status},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        page = max(1, int(request.query_params.get('page', 1)))
        page_size = min(MAX_PAGE_SIZE, max(1, int(request.query_params.get('page_size', 50))))
    except ValueError:
        return Response({'error': 'page and page_size must be integers.'},
                        status=status.HTTP_400_BAD_REQUEST)

    result_dir = os.path.join(settings.MEDIA_ROOT, job.result_file.name)
    df = pd.read_parquet(result_dir)
    if ROW_ID_COL in df.columns:
        df = df.sort_values(ROW_ID_COL).drop(columns=[ROW_ID_COL])

    total = len(df)
    start = (page - 1) * page_size
    page_df = df.iloc[start:start + page_size]

    return Response({
        'page': page,
        'page_size': page_size,
        'total_rows': total,
        'total_pages': (total + page_size - 1) // page_size,
        'columns': list(df.columns),
        'rows': page_df.to_dict(orient='records'),
    })