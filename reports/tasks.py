import csv
import io
import boto3
from celery import shared_task
from django.conf import settings
from django.utils import timezone
from .models import Report
from assignments.models import Assignment, AssignmentProgress
from accounts.models import User
from audit.models import AuditLog

@shared_task
def generate_report(report_id):
    try:
        report = Report.objects.get(id=report_id)
        report.status = 'PROCESSING'
        report.save()
        
        # Generate CSV content based on report type
        if report.report_type == 'PROGRESS':
            csv_content = generate_progress_report(report.filters)
        elif report.report_type == 'COMPLETION':
            csv_content = generate_completion_report(report.filters)
        elif report.report_type == 'TEAM_SUMMARY':
            csv_content = generate_team_summary_report(report.filters)
        elif report.report_type == 'AUDIT_LOG':
            csv_content = generate_audit_log_report(report.filters)
        else:
            raise ValueError(f"Unknown report type: {report.report_type}")
        
        # Upload to S3
        s3_key = f"reports/{report.organization.slug}/{report.id}/{report.name}.csv"
        s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME
        )
        
        s3_client.put_object(
            Bucket=settings.AWS_STORAGE_BUCKET_NAME,
            Key=s3_key,
            Body=csv_content.encode('utf-8'),
            ContentType='text/csv'
        )
        
        # Update report status
        report.status = 'COMPLETED'
        report.s3_key = s3_key
        report.file_size = len(csv_content.encode('utf-8'))
        report.completed_at = timezone.now()
        report.save()
        
        return f"Report {report.name} generated successfully"
    
    except Report.DoesNotExist:
        return f"Report {report_id} not found"
    except Exception as e:
        try:
            report = Report.objects.get(id=report_id)
            report.status = 'FAILED'
            report.error_message = str(e)
            report.save()
        except:
            pass
        return f"Failed to generate report: {str(e)}"

def generate_progress_report(filters):
    """Memory-efficient progress report generation"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Headers
    writer.writerow([
        'Learner Name', 'Learner Email', 'Course Title', 'Status', 
        'Progress %', 'Assigned Date', 'Due Date', 'Started Date', 'Completed Date',
        'Time Spent (Hours)', 'Modules Completed', 'Total Modules'
    ])
    
    # Build query with filters
    assignments = Assignment.objects.select_related('learner', 'course', 'assigned_by')
    
    # Apply organization/team filters for security
    if filters.get('organization_id'):
        assignments = assignments.filter(learner__organization_id=filters['organization_id'])
    if filters.get('team_id'):
        assignments = assignments.filter(learner__team_id=filters['team_id'])
    if filters.get('course_id'):
        assignments = assignments.filter(course_id=filters['course_id'])
    if filters.get('status'):
        assignments = assignments.filter(status=filters['status'])
    if filters.get('date_from'):
        assignments = assignments.filter(created_at__gte=filters['date_from'])
    if filters.get('date_to'):
        assignments = assignments.filter(created_at__lte=filters['date_to'])
    
    # Use iterator for memory efficiency
    for assignment in assignments.iterator(chunk_size=1000):
        # Get progress data
        progress_records = AssignmentProgress.objects.filter(assignment=assignment)
        total_time_seconds = sum(p.time_spent_seconds for p in progress_records)
        total_time_hours = total_time_seconds / 3600 if total_time_seconds else 0
        completed_modules = progress_records.filter(completed=True).count()
        total_modules = assignment.course.modules.count()
        
        writer.writerow([
            assignment.learner.full_name,
            assignment.learner.email,
            assignment.course.title,
            assignment.status,
            f"{assignment.completion_percentage:.1f}%",
            assignment.created_at.strftime('%Y-%m-%d'),
            assignment.due_date.strftime('%Y-%m-%d'),
            assignment.started_at.strftime('%Y-%m-%d') if assignment.started_at else '',
            assignment.completed_at.strftime('%Y-%m-%d') if assignment.completed_at else '',
            f"{total_time_hours:.2f}",
            completed_modules,
            total_modules
        ])
    
    return output.getvalue()

def generate_completion_report(filters):
    """Course completion statistics"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        'Course Title', 'Total Assigned', 'Completed', 'In Progress', 
        'Not Started', 'Overdue', 'Completion Rate %', 'Avg Time to Complete (Days)'
    ])
    
    # Get courses with assignment counts
    from django.db.models import Count, Q, Avg
    from courses.models import Course
    
    courses = Course.objects.filter(
        organization_id=filters.get('organization_id')
    ).annotate(
        total_assigned=Count('assignment'),
        completed_count=Count('assignment', filter=Q(assignment__status='COMPLETED')),
        in_progress_count=Count('assignment', filter=Q(assignment__status='IN_PROGRESS')),
        not_started_count=Count('assignment', filter=Q(assignment__status='ASSIGNED')),
        overdue_count=Count('assignment', filter=Q(assignment__status='OVERDUE'))
    )
    
    if filters.get('team_id'):
        courses = courses.filter(assignment__learner__team_id=filters['team_id'])
    
    for course in courses.iterator(chunk_size=500):
        completion_rate = (course.completed_count / course.total_assigned * 100) if course.total_assigned > 0 else 0
        
        # Calculate average completion time
        completed_assignments = Assignment.objects.filter(
            course=course, 
            status='COMPLETED',
            completed_at__isnull=False
        )
        
        avg_days = 0
        if completed_assignments.exists():
            total_days = sum(
                (a.completed_at - a.created_at).days 
                for a in completed_assignments
            )
            avg_days = total_days / completed_assignments.count()
        
        writer.writerow([
            course.title,
            course.total_assigned,
            course.completed_count,
            course.in_progress_count,
            course.not_started_count,
            course.overdue_count,
            f"{completion_rate:.1f}%",
            f"{avg_days:.1f}"
        ])
    
    return output.getvalue()

def generate_team_summary_report(filters):
    """Team performance summary"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        'Team Name', 'Total Learners', 'Active Assignments', 
        'Completed Assignments', 'Avg Progress %', 'Total Time Spent (Hours)'
    ])
    
    from organizations.models import Team
    from django.db.models import Count, Avg
    
    teams = Team.objects.filter(
        organization_id=filters.get('organization_id')
    ).annotate(
        learner_count=Count('user', filter=Q(user__role='LEARNER')),
        active_assignments=Count('user__assignments', filter=Q(user__assignments__status__in=['ASSIGNED', 'IN_PROGRESS'])),
        completed_assignments=Count('user__assignments', filter=Q(user__assignments__status='COMPLETED'))
    )
    
    if filters.get('team_id'):
        teams = teams.filter(id=filters['team_id'])
    
    for team in teams.iterator(chunk_size=100):
        # Calculate average progress and total time
        team_assignments = Assignment.objects.filter(learner__team=team)
        avg_progress = sum(a.completion_percentage for a in team_assignments) / team_assignments.count() if team_assignments.exists() else 0
        
        total_time_seconds = AssignmentProgress.objects.filter(
            assignment__learner__team=team
        ).aggregate(total=models.Sum('time_spent_seconds'))['total'] or 0
        total_time_hours = total_time_seconds / 3600
        
        writer.writerow([
            team.name,
            team.learner_count,
            team.active_assignments,
            team.completed_assignments,
            f"{avg_progress:.1f}%",
            f"{total_time_hours:.2f}"
        ])
    
    return output.getvalue()

def generate_audit_log_report(filters):
    """Audit log report for compliance"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        'Timestamp', 'Actor', 'Action', 'Object Type', 'Object ID', 
        'IP Address', 'Metadata'
    ])
    
    # Build audit log query
    audit_logs = AuditLog.objects.select_related('actor')
    
    if filters.get('organization_id'):
        audit_logs = audit_logs.filter(organization_id=filters['organization_id'])
    if filters.get('action'):
        audit_logs = audit_logs.filter(action=filters['action'])
    if filters.get('date_from'):
        audit_logs = audit_logs.filter(created_at__gte=filters['date_from'])
    if filters.get('date_to'):
        audit_logs = audit_logs.filter(created_at__lte=filters['date_to'])
    
    # Use iterator for memory efficiency
    for log in audit_logs.iterator(chunk_size=2000):
        writer.writerow([
            log.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            log.actor.full_name if log.actor else 'System',
            log.action,
            log.content_type.model if log.content_type else '',
            log.object_id,
            log.ip_address or '',
            str(log.metadata)
        ])
    
    return output.getvalue()