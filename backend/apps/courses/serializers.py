from rest_framework import serializers
from .models import Course, Batch, Enrolment


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = '__all__'

    def validate_fee(self, value):
        if value < 0:
            raise serializers.ValidationError('Fee cannot be negative.')
        return value

    def validate_duration_weeks(self, value):
        if value < 1:
            raise serializers.ValidationError('Duration must be at least one week.')
        return value


class BatchSerializer(serializers.ModelSerializer):
    course_name = serializers.StringRelatedField(source='course')
    teacher_name = serializers.StringRelatedField(source='teacher')

    class Meta:
        model = Batch
        fields = '__all__'

    def validate(self, attrs):
        def value(key):
            return attrs.get(key, getattr(self.instance, key, None))
        if value('end_date') < value('start_date'):
            raise serializers.ValidationError({'end_date': 'End date must follow start date.'})
        if value('status') != 'inactive' and any(value(k).status != 'active' for k in ('course', 'teacher')):
            raise serializers.ValidationError('Active batches require an active course and teacher.')
        return attrs


class EnrolmentSerializer(serializers.ModelSerializer):
    student_name = serializers.StringRelatedField(source='student')
    batch_name = serializers.StringRelatedField(source='batch')

    class Meta:
        model = Enrolment
        fields = '__all__'

    def validate(self, attrs):
        def value(key):
            return attrs.get(key, getattr(self.instance, key, None))
        # Preserve historical links; deactivate rather than reassign an enrolment.
        if self.instance and any(value(k) != getattr(self.instance, k) for k in ('student', 'batch')):
            raise serializers.ValidationError('Existing enrolment links cannot be changed.')
        if value('status') != 'inactive' and (value('student').status != 'active' or value('batch').status != 'active' or value('batch').course.status != 'active'):
            raise serializers.ValidationError('Active enrolment requires an active student, batch and course.')
        return attrs
