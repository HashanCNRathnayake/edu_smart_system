import base64
import binascii
from io import BytesIO
import re
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .models import InstitutionProfile


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstitutionProfile
        fields = ('name', 'tagline', 'description', 'email', 'phone', 'whatsapp', 'address', 'logo')

    def validate_whatsapp(self, value):
        if value and not re.fullmatch(r'[1-9][0-9]{6,14}', value):
            raise serializers.ValidationError('Use international digits only, e.g. 947XXXXXXXX.')
        return value

    def validate_logo(self, value):
        # Re-encode raster images; never serve arbitrary uploaded SVG or HTML.
        if not value:
            return ''
        if len(value) > 3_000_000:
            raise serializers.ValidationError('Logo exceeds 2 MB.')
        try:
            prefix, encoded = value.split(',', 1)
            if prefix not in ('data:image/png;base64', 'data:image/jpeg;base64', 'data:image/webp;base64'):
                raise ValueError()
            raw = base64.b64decode(encoded, validate=True)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError()
            with Image.open(BytesIO(raw)) as image:
                if image.width * image.height > 16_000_000:
                    raise ValueError()
                image = ImageOps.exif_transpose(image).convert('RGBA')
                image.thumbnail((384, 384))
                out = BytesIO()
                image.save(out, format='PNG')
            return 'data:image/png;base64,' + base64.b64encode(out.getvalue()).decode('ascii')
        except (ValueError, OSError, binascii.Error, UnidentifiedImageError, Image.DecompressionBombError):
            raise serializers.ValidationError('Upload a valid PNG, JPEG or WebP logo up to 2 MB.')


@api_view(['GET'])
@permission_classes([AllowAny])
def public_profile(request):
    obj = InstitutionProfile.objects.filter(pk=1).first()
    return Response(ProfileSerializer(obj or InstitutionProfile()).data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    if not request.user.is_superuser:
        return Response({'detail': 'Administrator only.'}, status=403)
    obj, _ = InstitutionProfile.objects.get_or_create(pk=1)
    serializer = ProfileSerializer(obj, data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)
