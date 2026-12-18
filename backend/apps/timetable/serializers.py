from django.db import connection, transaction
from django.db.models import Q
from rest_framework import serializers
from .models import Classroom, ScheduledClass


class ClassroomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classroom
        fields = '__all__'

    def validate_capacity(self, value):
        if value < 1:
            raise serializers.ValidationError('Capacity must be positive.')
        return value


class ScheduledClassSerializer(serializers.ModelSerializer):
    batch_name = serializers.StringRelatedField(source='batch')
    teacher_name = serializers.StringRelatedField(source='teacher')
    classroom_name = serializers.StringRelatedField(source='classroom')

    class Meta:
        model = ScheduledClass
        fields = '__all__'

    def validate(self, attrs):
        return self.check_schedule(attrs, self.instance)

    @staticmethod
    def check_schedule(attrs, instance):
        def value(key, default=None):
            return attrs.get(key, getattr(instance, key, default))
        if value('end_time') <= value('start_time'):
            raise serializers.ValidationError('End time must be after start time.')
        if value('status', 'scheduled') == 'cancelled':
            return attrs
        batch, teacher, room = (value(k) for k in ('batch', 'teacher', 'classroom'))
        if any(r.status != 'active' for r in (batch, batch.course, teacher, room)):
            raise serializers.ValidationError('Select active academic records and classroom.')
        if teacher.pk != batch.teacher_id:
            raise serializers.ValidationError('Select the teacher assigned to this batch.')
        if not batch.start_date <= value('date') <= batch.end_date:
            raise serializers.ValidationError('Class date must fall within batch dates.')
        if batch.enrolment_set.filter(status='active').count() > room.capacity:
            raise serializers.ValidationError('Classroom capacity is insufficient.')
        conflicts = ScheduledClass.objects.filter(date=value('date'), status='scheduled', start_time__lt=value('end_time'), end_time__gt=value('start_time')).filter(Q(batch=batch) | Q(teacher=teacher) | Q(classroom=room))
        if instance:
            conflicts = conflicts.exclude(pk=instance.pk)
        if conflicts.exists():
            raise serializers.ValidationError('Schedule overlaps an existing batch, teacher or classroom booking.')
        return attrs

    @staticmethod
    def lock_schedule():
        # Serialize schedule writes in PostgreSQL, including concurrent inserts.
        if connection.vendor == 'postgresql':
            with connection.cursor() as cursor:
                cursor.execute('SELECT pg_advisory_xact_lock(%s)', [624006])

    @transaction.atomic
    def create(self, validated_data):
        self.lock_schedule()
        self.check_schedule(validated_data, None)
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        self.lock_schedule()
        instance.refresh_from_db()
        self.check_schedule(validated_data, instance)
        return super().update(instance, validated_data)
