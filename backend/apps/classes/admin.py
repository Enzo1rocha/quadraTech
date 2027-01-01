from django.contrib import admin
from .models import Class, ClassShift


@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):
    list_display = [
        'acronym_and_year', 'course_name', 'shift',
        'number_of_students', 'is_active',
    ]
    list_filter = ['is_active', 'shift', 'class_days']
    search_fields = ['acronym_and_year', 'course_name']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(ClassShift)
class ClassShiftAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    readonly_fields = ['id', 'created_at']
