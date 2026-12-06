from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Subscription, User


@admin.register(User)
class FoodgramUserAdmin(UserAdmin):
    list_display = ("id", "username", "email", "first_name", "last_name", "is_staff")
    search_fields = ("email", "username", "first_name", "last_name")
    fieldsets = UserAdmin.fieldsets + (("Профиль", {"fields": ("avatar",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Контакты", {"fields": ("email", "first_name", "last_name")}),
    )


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "author", "created_at")
    search_fields = (
        "user__username",
        "user__email",
        "author__username",
        "author__email",
    )
    list_select_related = ("user", "author")
