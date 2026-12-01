from django.contrib import admin

from .models import ComplaintActivityLog, ComplaintImage, ComplaintRemark, Notification


@admin.register(ComplaintRemark)
class ComplaintRemarkAdmin(admin.ModelAdmin):
    list_display = ("complaint", "teacher", "created_at")


@admin.register(ComplaintImage)
class ComplaintImageAdmin(admin.ModelAdmin):
    list_display = ("complaint", "image")


@admin.register(ComplaintActivityLog)
class ComplaintActivityLogAdmin(admin.ModelAdmin):
    list_display = ("complaint", "action", "created_at", "actor")
    list_filter = ("action",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "complaint", "read_state", "created_at")
    list_filter = ("read_at", "created_at")
    search_fields = (
        "recipient__username",
        "recipient__email",
        "complaint__tracking_id",
        "complaint__title",
    )
    list_select_related = ("recipient", "complaint")

    def read_state(self, obj):
        return "Read" if obj.read_at else "Unread"

    read_state.short_description = "State"
