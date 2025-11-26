from django.db import models
from django.core.validators import MinValueValidator
from django.db.models import Q
from users.models import User


class PurchaseRequest(models.Model):
    """
    Purchase Request model representing a procurement request
    with multi-level approval workflow
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Relationships
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_requests')
    
    # File attachments
    proforma = models.FileField(upload_to='proformas/', blank=True, null=True)
    purchase_order = models.FileField(upload_to='purchase_orders/', blank=True, null=True)
    receipt = models.FileField(upload_to='receipts/', blank=True, null=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    rejected_at = models.DateTimeField(blank=True, null=True)
    
    # Approval tracking
    level_1_approved = models.BooleanField(default=False)
    level_1_approved_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        related_name='level_1_approvals',
        blank=True, 
        null=True
    )
    level_1_approved_at = models.DateTimeField(blank=True, null=True)
    
    level_2_approved = models.BooleanField(default=False)
    level_2_approved_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        related_name='level_2_approvals',
        blank=True, 
        null=True
    )
    level_2_approved_at = models.DateTimeField(blank=True, null=True)
    
    rejection_reason = models.TextField(blank=True, null=True)
    rejected_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name='rejected_requests',
        blank=True,
        null=True
    )
    
    class Meta:
        db_table = 'purchase_requests'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['created_by', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.get_status_display()} (${self.amount})"
    
    def can_be_updated(self):
        """Check if request can still be updated (only if pending)"""
        return self.status == 'pending'
    
    def can_be_approved(self):
        """Check if request can be approved (must be pending)"""
        return self.status == 'pending'
    
    def can_be_rejected(self):
        """Check if request can be rejected (must be pending)"""
        return self.status == 'pending'
    
    def is_fully_approved(self):
        """Check if all required approvals are complete"""
        return self.level_1_approved and self.level_2_approved
    
    def approve_level_1(self, approver):
        """Approve at level 1"""
        if not self.can_be_approved():
            raise ValueError("Request cannot be approved in current state")
        
        from django.utils import timezone
        self.level_1_approved = True
        self.level_1_approved_by = approver
        self.level_1_approved_at = timezone.now()
        
        # If level 2 is also approved, mark as fully approved
        if self.level_2_approved:
            self.status = 'approved'
            self.approved_at = timezone.now()
        
        self.save()
    
    def approve_level_2(self, approver):
        """Approve at level 2"""
        if not self.can_be_approved():
            raise ValueError("Request cannot be approved in current state")
        
        from django.utils import timezone
        self.level_2_approved = True
        self.level_2_approved_by = approver
        self.level_2_approved_at = timezone.now()
        
        # If level 1 is also approved, mark as fully approved
        if self.level_1_approved:
            self.status = 'approved'
            self.approved_at = timezone.now()
        
        self.save()
    
    def reject(self, approver, reason):
        """Reject the request"""
        if not self.can_be_rejected():
            raise ValueError("Request cannot be rejected in current state")
        
        from django.utils import timezone
        self.status = 'rejected'
        self.rejected_by = approver
        self.rejected_at = timezone.now()
        self.rejection_reason = reason
        self.save()


class RequestItem(models.Model):
    """
    Individual items within a purchase request
    """
    purchase_request = models.ForeignKey(PurchaseRequest, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    
    class Meta:
        db_table = 'request_items'
    
    def __str__(self):
        return f"{self.description} - {self.quantity} x ${self.unit_price}"
    
    @property
    def total_price(self):
        """Calculate total price for this item"""
        return self.quantity * self.unit_price


class Approval(models.Model):
    """
    Track approval history for audit purposes
    """
    purchase_request = models.ForeignKey(PurchaseRequest, on_delete=models.CASCADE, related_name='approval_history')
    approver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='approvals')
    approval_level = models.IntegerField()  # 1 or 2
    action = models.CharField(max_length=20, choices=[('approved', 'Approved'), ('rejected', 'Rejected')])
    comments = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'approvals'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Level {self.approval_level} {self.action} by {self.approver}"

