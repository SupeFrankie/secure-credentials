# sharing/serializers.py
from rest_framework import serializers
from .models import CredentialShare
from accounts.models import User

class CredentialShareSerializer(serializers.ModelSerializer):
    credential_title = serializers.CharField(source='credential.title', read_only=True)
    shared_by_name = serializers.CharField(source='shared_by.get_full_name', read_only=True)
    shared_with_name = serializers.CharField(source='shared_with.get_full_name', read_only=True)
    shared_with_email = serializers.EmailField(source='shared_with.email', read_only=True)

    class Meta:
        model = CredentialShare
        fields = ['id', 'credential', 'credential_title', 'shared_by', 'shared_by_name',
                 'shared_with', 'shared_with_name', 'shared_with_email', 'permission',
                 'status', 'shared_at', 'accepted_at', 'message']
        read_only_fields = ['id', 'shared_by', 'shared_at', 'accepted_at']

class ShareCredentialSerializer(serializers.Serializer):
    user_email = serializers.EmailField()
    permission = serializers.ChoiceField(choices=CredentialShare.PERMISSION_CHOICES)
    message = serializers.CharField(required=False, allow_blank=True)

    def validate_user_email(self, value):
        try:
            user = User.objects.get(email=value, is_active=True, role='user')
            return user
        except User.DoesNotExist:
            raise serializers.ValidationError("User not found or inactive")

    def create(self, validated_data):
        credential = self.context['credential']
        shared_by = self.context['request'].user
        shared_with = validated_data['user_email']  # This is now a User object

        # check if already shared
        if CredentialShare.objects.filter(credential=credential, shared_with=shared_with).exists():
            raise serializers.ValidationError("Credential already shared with this user")

        share = CredentialShare.objects.create(
            credential=credential,
            shared_by=shared_by,
            shared_with=shared_with,
            permission=validated_data['permission'],
            message=validated_data.get('message', '')
        )

        # send email notification (will be handled by signal or celery task)
        #installed and created tasks.py, edit later
        from notifications.tasks import send_share_notification
        send_share_notification.delay(share.id)

        return share