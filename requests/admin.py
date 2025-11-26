from django.contrib import admin
from .models import PurchaseRequest, RequestItem, Approval


class RequestItemInline(admin.TabularInline):
    model = RequestItem
    extra = 1


class ApprovalInline(admin.TabularInline):
    model = Approval
    extra = 0
    readonly_fields = ['approver', 'approval_level', 'action', 'comments', 'created_at']


@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_by', 'amount', 'status', 'created_at', 'is_fully_approved')
    list_filter = ('status', 'created_at', 'level_1_approved', 'level_2_approved')
    search_fields = ('title', 'description', 'created_by__username')
    readonly_fields = ('created_at', 'updated_at', 'approved_at', 'rejected_at')
    inlines = [RequestItemInline, ApprovalInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'amount', 'status', 'created_by')
        }),
        ('Approval Status', {
            'fields': (
                'level_1_approved', 'level_1_approved_by', 'level_1_approved_at',
                'level_2_approved', 'level_2_approved_by', 'level_2_approved_at',
            )
        }),
        ('Rejection Info', {
            'fields': ('rejection_reason', 'rejected_by', 'rejected_at')
        }),
        ('Attachments', {
            'fields': ('proforma', 'purchase_order', 'receipt')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'approved_at')
        }),
    )


@admin.register(RequestItem)
class RequestItemAdmin(admin.ModelAdmin):
    list_display = ('purchase_request', 'description', 'quantity', 'unit_price', 'total_price')
    list_filter = ('purchase_request__status',)


@admin.register(Approval)
class ApprovalAdmin(admin.ModelAdmin):
    list_display = ('purchase_request', 'approver', 'approval_level', 'action', 'created_at')
    list_filter = ('action', 'approval_level', 'created_at')
    readonly_fields = ('created_at',)

