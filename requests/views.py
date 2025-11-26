from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django.db import transaction
from .models import PurchaseRequest, Approval
from .serializers import PurchaseRequestSerializer, PurchaseRequestListSerializer
from users.permissions import IsStaff, IsApprover
from documents.services import DocumentProcessor


class PurchaseRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing purchase requests
    """
    queryset = PurchaseRequest.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'amount', 'status']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return PurchaseRequestListSerializer
        return PurchaseRequestSerializer
    
    def get_queryset(self):
        """
        Filter queryset based on user role:
        - Staff: only their own requests
        - Approvers: pending requests they can approve
        - Finance: all requests
        """
        user = self.request.user
        
        if user.is_staff_member():
            # Staff can only see their own requests
            return PurchaseRequest.objects.filter(created_by=user)
        elif user.is_finance():
            # Finance can see all requests
            return PurchaseRequest.objects.all()
        elif user.is_approver():
            # Approvers can see requests they need to approve or have approved
            if user.role == 'approver_level_1':
                return PurchaseRequest.objects.filter(
                    Q(status='pending') | 
                    Q(level_1_approved_by=user) |
                    Q(level_2_approved_by=user)
                )
            elif user.role == 'approver_level_2':
                return PurchaseRequest.objects.filter(
                    Q(status='pending') | 
                    Q(level_2_approved_by=user) |
                    Q(level_1_approved_by=user)
                )
        
        return PurchaseRequest.objects.none()
    
    def get_permissions(self):
        """
        Set permissions based on action
        """
        if self.action in ['create', 'update', 'partial_update']:
            permission_classes = [IsStaff]
        elif self.action in ['approve', 'reject']:
            permission_classes = [IsApprover]
        elif self.action == 'submit_receipt':
            permission_classes = [IsStaff]
        else:
            permission_classes = [IsAuthenticated]
        
        return [permission() for permission in permission_classes]
    
    def perform_create(self, serializer):
        """Create request and set creator"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['patch'])
    def approve(self, request, pk=None):
        """
        Approve a purchase request
        Level 1 approvers approve at level 1, Level 2 at level 2
        """
        purchase_request = self.get_object()
        
        if not purchase_request.can_be_approved():
            return Response(
                {'error': 'Request cannot be approved in its current state'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        approver = request.user
        comments = request.data.get('comments', '')
        
        try:
            with transaction.atomic():
                if approver.role == 'approver_level_1':
                    if purchase_request.level_1_approved:
                        return Response(
                            {'error': 'Request already approved at level 1'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    purchase_request.approve_level_1(approver)
                    approval_level = 1
                elif approver.role == 'approver_level_2':
                    if purchase_request.level_2_approved:
                        return Response(
                            {'error': 'Request already approved at level 2'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    purchase_request.approve_level_2(approver)
                    approval_level = 2
                else:
                    return Response(
                        {'error': 'User does not have approval permissions'},
                        status=status.HTTP_403_FORBIDDEN
                    )
                
                # Create approval record
                Approval.objects.create(
                    purchase_request=purchase_request,
                    approver=approver,
                    approval_level=approval_level,
                    action='approved',
                    comments=comments
                )
                
                # If fully approved, generate PO
                if purchase_request.is_fully_approved():
                    processor = DocumentProcessor()
                    po_file = processor.generate_purchase_order(purchase_request)
                    if po_file:
                        purchase_request.purchase_order = po_file
                        purchase_request.save()
        
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(purchase_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=['patch'])
    def reject(self, request, pk=None):
        """
        Reject a purchase request
        """
        purchase_request = self.get_object()
        
        if not purchase_request.can_be_rejected():
            return Response(
                {'error': 'Request cannot be rejected in its current state'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        approver = request.user
        reason = request.data.get('reason', '')
        comments = request.data.get('comments', '')
        
        if not reason:
            return Response(
                {'error': 'Rejection reason is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            with transaction.atomic():
                # Determine approval level
                if approver.role == 'approver_level_1':
                    approval_level = 1
                elif approver.role == 'approver_level_2':
                    approval_level = 2
                else:
                    return Response(
                        {'error': 'User does not have approval permissions'},
                        status=status.HTTP_403_FORBIDDEN
                    )
                
                purchase_request.reject(approver, reason)
                
                # Create approval record
                Approval.objects.create(
                    purchase_request=purchase_request,
                    approver=approver,
                    approval_level=approval_level,
                    action='rejected',
                    comments=comments or reason
                )
        
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(purchase_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def submit_receipt(self, request, pk=None):
        """
        Submit receipt for a purchase request
        Validates receipt against PO
        """
        purchase_request = self.get_object()
        
        if purchase_request.status != 'approved':
            return Response(
                {'error': 'Can only submit receipt for approved requests'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if 'receipt' not in request.FILES:
            return Response(
                {'error': 'Receipt file is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        receipt_file = request.FILES['receipt']
        purchase_request.receipt = receipt_file
        purchase_request.save()
        
        # Validate receipt against PO
        processor = DocumentProcessor()
        validation_result = processor.validate_receipt(purchase_request)
        
        return Response({
            'message': 'Receipt submitted successfully',
            'validation': validation_result
        })

