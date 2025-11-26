from rest_framework import serializers
from .models import PurchaseRequest, RequestItem, Approval
from users.serializers import UserSerializer


class RequestItemSerializer(serializers.ModelSerializer):
    """Serializer for request items"""
    total_price = serializers.ReadOnlyField()
    
    class Meta:
        model = RequestItem
        fields = ['id', 'description', 'quantity', 'unit_price', 'total_price']


class ApprovalSerializer(serializers.ModelSerializer):
    """Serializer for approval history"""
    approver = UserSerializer(read_only=True)
    
    class Meta:
        model = Approval
        fields = ['id', 'approver', 'approval_level', 'action', 'comments', 'created_at']


class PurchaseRequestSerializer(serializers.ModelSerializer):
    """Main serializer for purchase requests"""
    created_by = UserSerializer(read_only=True)
    level_1_approved_by = UserSerializer(read_only=True)
    level_2_approved_by = UserSerializer(read_only=True)
    rejected_by = UserSerializer(read_only=True)
    items = RequestItemSerializer(many=True, required=False)
    approval_history = ApprovalSerializer(many=True, read_only=True)
    can_be_updated = serializers.ReadOnlyField()
    can_be_approved = serializers.ReadOnlyField()
    is_fully_approved = serializers.ReadOnlyField()
    
    class Meta:
        model = PurchaseRequest
        fields = [
            'id', 'title', 'description', 'amount', 'status',
            'created_by', 'created_at', 'updated_at',
            'proforma', 'purchase_order', 'receipt',
            'level_1_approved', 'level_1_approved_by', 'level_1_approved_at',
            'level_2_approved', 'level_2_approved_by', 'level_2_approved_at',
            'rejection_reason', 'rejected_by', 'rejected_at', 'approved_at',
            'items', 'approval_history',
            'can_be_updated', 'can_be_approved', 'is_fully_approved',
        ]
        read_only_fields = [
            'id', 'created_by', 'created_at', 'updated_at',
            'level_1_approved', 'level_1_approved_by', 'level_1_approved_at',
            'level_2_approved', 'level_2_approved_by', 'level_2_approved_at',
            'rejected_by', 'rejected_at', 'approved_at', 'status',
        ]
    
    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        request = PurchaseRequest.objects.create(**validated_data)
        
        for item_data in items_data:
            RequestItem.objects.create(purchase_request=request, **item_data)
        
        return request
    
    def update(self, instance, validated_data):
        # Only allow updates if request is pending
        if instance.status != 'pending':
            raise serializers.ValidationError("Cannot update a request that is not pending")
        
        items_data = validated_data.pop('items', None)
        
        # Update basic fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update items if provided
        if items_data is not None:
            instance.items.all().delete()
            for item_data in items_data:
                RequestItem.objects.create(purchase_request=instance, **item_data)
        
        return instance


class PurchaseRequestListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views"""
    created_by = serializers.StringRelatedField()
    
    class Meta:
        model = PurchaseRequest
        fields = [
            'id', 'title', 'amount', 'status', 'created_by',
            'created_at', 'level_1_approved', 'level_2_approved',
        ]

