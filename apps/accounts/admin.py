from django.contrib import admin, messages
from django.utils import timezone

from apps.accounts.models import TelegramUser, Teacher


@admin.register(TelegramUser)
class TelegramUserAdmin(admin.ModelAdmin):
    list_display = ("telegram_id", "full_name", "username", "role", "is_admin", "is_blocked", "created_at")
    list_filter = ("organizer", "role", "is_admin", "is_blocked")
    search_fields = ("telegram_id", "full_name", "username", "phone")
    list_editable = ("is_admin", "is_blocked")


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "region", "center_name", "status", "student_count", "created_at")
    list_filter = ("organizer", "status", "region")
    search_fields = ("full_name", "phone", "center_name")
    readonly_fields = ("user", "reviewed_by", "reviewed_at", "created_at")
    actions = ("approve", "reject")

    @admin.display(description="o'quvchilar")
    def student_count(self, obj):
        return obj.students.count()

    def _set_status(self, request, queryset, status):
        # Eslatma: admin paneldan tasdiqlanganda ustozga Telegram xabar bormaydi (faqat botdan tasdiqlanganda).
        updated = queryset.exclude(status=status).update(status=status, reviewed_at=timezone.now())
        self.message_user(request, f"{updated} ta ustoz yangilandi.", messages.SUCCESS)

    @admin.action(description="Tanlanganlarni tasdiqlash")
    def approve(self, request, queryset):
        self._set_status(request, queryset, Teacher.Status.APPROVED)

    @admin.action(description="Tanlanganlarni rad etish")
    def reject(self, request, queryset):
        self._set_status(request, queryset, Teacher.Status.REJECTED)
