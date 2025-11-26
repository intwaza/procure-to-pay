from rest_framework import permissions


class IsStaff(permissions.BasePermission):
    """Permission to check if user is staff"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'staff'


class IsApprover(permissions.BasePermission):
    """Permission to check if user is any level approver"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_approver()


class IsFinance(permissions.BasePermission):
    """Permission to check if user is finance team"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_finance()


class IsStaffOrFinance(permissions.BasePermission):
    """Permission for staff or finance team"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.role == 'staff' or request.user.is_finance())

