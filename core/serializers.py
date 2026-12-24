from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import DirectEnquiry, Property, Company, DataSource, UserMaster

User = get_user_model()


class DirectEnquirySerializer(serializers.ModelSerializer):

    property_id = serializers.IntegerField(required=False, allow_null=True)
    company_id = serializers.IntegerField(required=False, allow_null=True)
    data_source = serializers.CharField(required=False)

    class Meta:
        model = DirectEnquiry
        fields = [
            'customer_name',
            'customer_mobile',
            'customer_email',
            'customer_budget',
            'remarks',
            'property_id',
            'company_id',
            'data_source'
        ]

    def validate_customer_mobile(self, value):
        if not value or len(value) < 10:
            raise serializers.ValidationError("Invalid mobile number")
        return value

    def create(self, validated_data):

        property_id = validated_data.pop('property_id', None)
        company_id = validated_data.pop('company_id', None)
        data_source_name = validated_data.pop('data_source', None)

        property_obj = Property.objects.filter(id=property_id).first() if property_id else None
        company_obj = Company.objects.filter(id=company_id).first() if company_id else None

        data_source_obj = None
        if data_source_name:
            data_source_obj, _ = DataSource.objects.get_or_create(
                DataSourceName=data_source_name
            )

        # 🔥 IMPORTANT FIX
        api_user = UserMaster.objects.get(id=8)  # or filter(is_system_user=True)

        enquiry = DirectEnquiry.objects.create(
            **validated_data,
            property_field=property_obj,
            company=company_obj,
            DataSource=data_source_obj,
            CreatedBy=api_user,
            ModifiedBy=api_user,
            InsertedBy=api_user
        )

        return enquiry
