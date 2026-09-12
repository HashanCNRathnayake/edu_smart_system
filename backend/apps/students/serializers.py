from rest_framework import serializers

from .models import Student


class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            "id",
            "student_number",
            "first_name",
            "last_name",
            "date_of_birth",
            "email",
            "phone",
            "address",
            "guardian_name",
            "guardian_phone",
            "status",
            "created_by",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_by",
            "created_at",
            "updated_at",
        ]

    def validate_student_number(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Student number cannot be empty."
            )

        return value
    