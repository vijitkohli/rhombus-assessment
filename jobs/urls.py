from django.urls import path
from . import views

urlpatterns = [
  path('reset/', views.reset_all),
  path('columns/', views.peek_columns),
  path('jobs/', views.jobs_collection),
  path('jobs/<int:job_id>/', views.get_job),
  path('jobs/<int:job_id>/cancel/', views.cancel_job),
  path('jobs/<int:job_id>/result/', views.get_result),
]
