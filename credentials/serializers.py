# credentials/serializers.py
from rest_framework import serializers
from .models import Credential
from sharing.models import CredentialShare

class CredentialSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    shares_count = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_share = serializers.SerializerMethodField()

    class Meta:
        model = Credential
        fields = ['id', 'title', 'description', 'user_name', 'created_at', 'updated_at', 
                 'shares_count', 'can_edit', 'can_share']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_shares_count(self, obj):
        return obj.shares.filter(status='accepted').count()

    def get_can_edit(self, obj):
        user = self.context['request'].user
        # owner can edit, or users with write permission
        if obj.user == user:
            return True
        
        share = obj.shares.filter(shared_with=user, status='accepted', permission='write').first()
        return share is not None

    def get_can_share(self, obj):
        user = self.context['request'].user
        return obj.user == user

class CredentialCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    content = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)

    def create(self, validated_data):
        from .services import EncryptionService
        user = self.context['request'].user
        
        return EncryptionService.create_credential(
            user=user,
            title=validated_data['title'],
            description=validated_data.get('description', ''),
            content=validated_data['content'],
            password=validated_data['password']
        )

class CredentialUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    content = serializers.CharField(write_only=True, required=False)
    password = serializers.CharField(write_only=True)

    def update(self, instance, validated_data):
        from .services import EncryptionService
        
        # Update basic fields
        if 'title' in validated_data:
            instance.title = validated_data['title']
        if 'description' in validated_data:
            instance.description = validated_data['description']
        
        # Update content if provided
        if 'content' in validated_data:
            user = self.context['request'].user
            EncryptionService.update_credential_content(
                credential=instance,
                content=validated_data['content'],
                user=user,
                password=validated_data['password']
            )
        else:
            instance.save()
        
        return instance

class CredentialDecryptSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        from .services import EncryptionService
        
        credential = self.context['credential']
        user = self.context['request'].user
        password = attrs['password']

        try:
            decrypted_content = EncryptionService.decrypt_credential(credential, user, password)
            attrs['decrypted_content'] = decrypted_content
            return attrs
        except Exception as e:
            raise serializers.ValidationError(f"Failed to decrypt: {str(e)}")