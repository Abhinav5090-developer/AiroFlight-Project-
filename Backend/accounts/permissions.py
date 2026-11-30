from rest_framework.permissions import BasePermission


class IsActiveCustomer(BasePermission):

    message = "Active customer access only."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and not user.is_staff
            and not user.is_superuser
            and getattr(user,'profile',None)
            and user.profile.email_verified
        )