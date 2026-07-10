from rest_framework import serializers
from .models import Job

class JobSerializer(serializers.ModelSerializer):
  class Meta:
    model = Job
    fields = [
      'id',
      'uploaded_file',
      'nl_prompt',
      'target_columns',
      'replacement_value',
      'status',
      'progress',
      'error_message',
      'result_file',
      'created_at',
      'updated_at',
    ]
    read_only_fields = [
      'id', 'status', 'progress', 'error_message',
      'result_file', 'created_at', 'updated_at',
    ]
