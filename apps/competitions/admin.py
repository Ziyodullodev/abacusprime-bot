from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone

from apps.competitions.models import (
    AgeCategory, Competition, ParentLink, Result, Stage, StageParticipant, Student,
)
from apps.competitions.services.excel import export_students


@admin.register(AgeCategory)
class AgeCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "min_age", "max_age", "exception_min_age", "order", "organizer")
    list_filter = ("organizer",)


class StageInline(admin.TabularInline):
    model = Stage
    extra = 0
    fields = ("number", "date", "list_deadline", "is_locked", "pass_percent", "fee", "results_published")


@admin.register(Competition)
class CompetitionAdmin(admin.ModelAdmin):
    list_display = ("name", "year", "organizer", "is_active")
    list_filter = ("organizer", "is_active")
    filter_horizontal = ("regions",)
    inlines = [StageInline]


@admin.register(Stage)
class StageAdmin(admin.ModelAdmin):
    list_display = ("__str__", "date", "list_deadline", "is_locked", "pass_percent", "fee", "results_published")
    list_filter = ("competition", "number")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("code", "full_name", "age", "age_category", "is_age_exception", "region", "teacher", "created_at")
    list_filter = ("competition", "region", "age_category", "is_age_exception")
    search_fields = ("code", "full_name", "teacher__full_name")
    readonly_fields = ("code", "created_at", "updated_at")
    autocomplete_fields = ("teacher",)
    list_select_related = ("age_category", "region", "teacher")
    actions = ("export_xlsx",)

    @admin.action(description="Excel'ga yuklab olish")
    def export_xlsx(self, request, queryset):
        data = export_students(queryset.select_related("age_category", "region", "teacher").order_by(
            "region__order", "age_category__order", "full_name"
        ))
        name = f"oquvchilar_{timezone.localdate():%Y%m%d}.xlsx"
        response = HttpResponse(
            data, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = f'attachment; filename="{name}"'
        return response


@admin.register(StageParticipant)
class StageParticipantAdmin(admin.ModelAdmin):
    list_display = ("student", "stage", "status", "is_paid")
    list_filter = ("stage", "status", "is_paid")
    search_fields = ("student__code", "student__full_name")
    list_select_related = ("student", "stage__competition")


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("participant", "score", "time_seconds", "rank_in_category")
    search_fields = ("participant__student__code", "participant__student__full_name")


@admin.register(ParentLink)
class ParentLinkAdmin(admin.ModelAdmin):
    list_display = ("parent", "student", "created_at")
    search_fields = ("student__code", "parent__full_name")
