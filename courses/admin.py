from django.contrib import admin
from .models import Course, CourseModule

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_by', 'visibility', 'team', 'is_active', 'created_at')
    list_filter = ('visibility', 'is_active', 'team', 'created_at')
    search_fields = ('title', 'description')
    ordering = ('-created_at',)

@admin.register(CourseModule)
class CourseModuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'order', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('title', 'course__title')
    ordering = ('course', 'order')