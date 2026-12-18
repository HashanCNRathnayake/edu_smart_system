from rest_framework import serializers
from .models import Teacher


class TeacherSerializer(serializers.ModelSerializer):
    teacher_number = serializers.CharField(read_only=True)

    class Meta:
        model = Teacher
        fields = ('id', 'teacher_number', 'first_name', 'last_name', 'email', 'phone',
                  'address', 'qualifications', 'employment_type', 'status', 'joined_on', 'user')
        read_only_fields = ('id',)

    def validate_user(self, value):
        # Linking a record must never grant or change authentication privileges.
        if value and (value.is_superuser or not value.groups.filter(name='Teacher').exists()):
            raise serializers.ValidationError('Select an existing Teacher account.')
        return value
