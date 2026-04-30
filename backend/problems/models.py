"""
Problem models for the CMS system.

This app defines the core problem management models:
- Problem: The main complaint/problem entity
- ProblemHistory: Audit trail of problem changes
- Assignment: Tracks problem assignments to support staff
"""
from django.db import models
from django.conf import settings


class Problem(models.Model):
    """
    Problem model representing a customer complaint.
    
    Each problem belongs to a consumer and goes through a lifecycle:
    NEW -> ASSIGNED -> IN_PROGRESS -> RESOLVED -> CLOSED
    """
    STATUS_CHOICES = [
        ('NEW', 'New'),
        ('ASSIGNED', 'Assigned'),
        ('IN_PROGRESS', 'In Progress'),
        ('RESOLVED', 'Resolved'),
        ('CLOSED', 'Closed'),
    ]
    
    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('URGENT', 'Urgent'),
    ]
    
    CATEGORY_CHOICES = [
        ('BILLING', 'Billing'),
        ('TECHNICAL', 'Technical'),
        ('SERVICE', 'Service'),
        ('ACCOUNT', 'Account'),
        ('OTHER', 'Other'),
    ]
    
    # Basic information
    problem_id = models.CharField(max_length=50, unique=True, db_index=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='OTHER')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='MEDIUM')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    
    # Relationships
    consumer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='problems',
        limit_choices_to={'role': 'CONSUMER'}
    )
    
    # Assignment tracking
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_problems',
        limit_choices_to={'role__in': ['SUPPORT_PERSON', 'HELP_DESK_AGENT']}
    )
    
    # Resolution information
    resolution_notes = models.TextField(blank=True, null=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_problems'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'problems'
        verbose_name = 'Problem'
        verbose_name_plural = 'Problems'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['category']),
            models.Index(fields=['priority']),
            models.Index(fields=['consumer']),
            models.Index(fields=['assigned_to']),
        ]
    
    def __str__(self):
        return f"{self.problem_id} - {self.title}"
    
    def save(self, *args, **kwargs):
        """Generate problem_id if not set."""
        if not self.problem_id:
            # Generate unique problem ID: PROB-YYYYMMDD-XXXX
            from datetime import datetime
            date_str = datetime.now().strftime('%Y%m%d')
            last_problem = Problem.objects.filter(
                problem_id__startswith=f'PROB-{date_str}'
            ).order_by('-problem_id').first()
            
            if last_problem:
                last_num = int(last_problem.problem_id.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            
            self.problem_id = f'PROB-{date_str}-{new_num:04d}'
        
        super().save(*args, **kwargs)


class ProblemHistory(models.Model):
    """
    Problem history model for audit trail.
    
    Tracks all changes to problems for compliance and transparency.
    """
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='history')
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=50)  # e.g., 'CREATED', 'STATUS_CHANGED', 'ASSIGNED'
    old_value = models.CharField(max_length=200, blank=True, null=True)
    new_value = models.CharField(max_length=200, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'problem_history'
        verbose_name = 'Problem History'
        verbose_name_plural = 'Problem Histories'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['problem']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.problem.problem_id} - {self.action} at {self.created_at}"


class Assignment(models.Model):
    """
    Assignment model tracking problem assignments.
    
    Records who assigned a problem to whom and when.
    """
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
        ('REASSIGNED', 'Reassigned'),
    ]
    
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='assignments')
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assignments_received'
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assignments_made'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'assignments'
        verbose_name = 'Assignment'
        verbose_name_plural = 'Assignments'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['problem']),
            models.Index(fields=['assigned_to']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.problem.problem_id} assigned to {self.assigned_to.username}"

