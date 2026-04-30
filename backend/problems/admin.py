from django.contrib import admin
from .models import Problem, ProblemHistory, Assignment


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ('problem_id', 'title', 'consumer', 'status', 'priority', 'category', 'assigned_to', 'created_at')
    list_filter = ('status', 'priority', 'category', 'created_at')
    search_fields = ('problem_id', 'title', 'description', 'consumer__username', 'consumer__email')
    readonly_fields = ('problem_id', 'created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('problem_id', 'title', 'description', 'category', 'priority', 'status')
        }),
        ('Assignment', {
            'fields': ('consumer', 'assigned_to')
        }),
        ('Resolution', {
            'fields': ('resolution_notes', 'resolved_at', 'resolved_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(ProblemHistory)
class ProblemHistoryAdmin(admin.ModelAdmin):
    list_display = ('problem', 'action', 'changed_by', 'old_value', 'new_value', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('problem__problem_id', 'action', 'notes')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('problem', 'assigned_to', 'assigned_by', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('problem__problem_id', 'assigned_to__username', 'assigned_by__username')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'

