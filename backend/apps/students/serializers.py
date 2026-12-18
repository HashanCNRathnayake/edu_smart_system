import base64
import io
from PIL import Image, ImageOps


from django.utils import timezone
from rest_framework import serializers

from .models import Student


class StudentSerializer(serializers.ModelSerializer):
    """Validate student data and keep institutional identifiers immutable."""

    photo_data = serializers.CharField(write_only=True, required=False, max_length=7000000)
    portrait = serializers.SerializerMethodField()

    def get_portrait(self, obj):
        return 'data:image/jpeg;base64,' + base64.b64encode(obj.photo).decode() if obj.photo else None

    def validate_photo_data(self, value):
        # Decode and normalize images, stripping metadata and limiting resource usage.
        try:
            raw = base64.b64decode(value.split(',', 1)[1], validate=True)
            if len(raw) > 5 * 1024 * 1024:
                raise ValueError()
            with Image.open(io.BytesIO(raw)) as image:
                if image.width * image.height > 16000000 or image.format not in ('JPEG', 'PNG', 'WEBP'):
                    raise ValueError()
                image = ImageOps.exif_transpose(image).convert('RGB')
                image.thumbnail((480, 480))
                output = io.BytesIO()
                image.save(output, format='JPEG', quality=85)
                return output.getvalue()
        except (ValueError, IndexError, OSError, Image.DecompressionBombError):
            raise serializers.ValidationError('Upload a valid JPG, PNG or WebP under 5 MB.')

    def update(self, instance, validated_data):
        if 'photo_data' in validated_data:
            validated_data['photo'] = validated_data.pop('photo_data')
        return super().update(instance, validated_data)

    class Meta:
        model = Student
        exclude = ('photo',)
        read_only_fields = ('id', 'student_number', 'created_by', 'created_at', 'updated_at')

    def validate_date_of_birth(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError('Date of birth cannot be in the future.')
        return value

    def create(self, validated_data):
        if 'photo_data' in validated_data:
            validated_data['photo'] = validated_data.pop('photo_data')
        from .numbering import create_student
        return create_student(validated_data)
