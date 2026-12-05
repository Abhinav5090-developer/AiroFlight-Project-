from rest_framework import serializers
from .models import Airport


class AirportSerializer(serializers.ModelSerializer):

    airport_code = serializers.CharField(max_length=3)

    class Meta:
        model = Airport

        fields = [
            'id',
            'airport_name',
            'airport_code',
            'city',
            'country',
            'is_active',
            'is_deleted',
            'created_at',
            'updated_at'
        ]

        read_only_fields = [
            'id',
            'is_deleted',
            'created_at',
            'updated_at'
        ]

    def validate_airport_code(self, value):

        value = value.strip().upper()

        if (
            len(value) != 3
            or not value.isascii()
            or not value.isalpha()
        ):
            raise serializers.ValidationError(
                "Airport code must contain 3 English letters."
            )

        queryset = Airport.objects.filter(
            airport_code__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "Airport code already exists."
            )

        return value