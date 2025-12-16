# Enterprise Learning Management System Backend

A production-grade, enterprise SaaS Learning Management System backend built with Django + DRF.

## 🔒 Security Architecture

### Role-Based Access Control (RBAC)
- **SuperAdmin**: Cross-organization platform access
- **Admin**: Organization-scoped access only  
- **Manager**: Team-scoped access only
- **Educator**: Own courses only
- **Learner**: Own assignments only

### Multi-Level Permission Enforcement
1. **Queryset-level filtering** - Prevents unauthorized data fetching
2. **Object-level permissions** - Prevents unauthorized modifications
3. **Scope enforcement** - No cross-org/team/ownership access

### Invitation-Only System
- No public registration
- Token-based invites with expiry
- Re-invite logic for same email
- Role upgrade/downgrade tracking
- Status management: PENDING/ACCEPTED/EXPIRED/REVOKED

## 🏗️ Architecture

```
Client → JWT Auth → Django + DRF → PostgreSQL
                                → Redis (Celery)
                                → S3 (Reports/Files)
                                → Audit Logs
```

## 📊 Core Features

### Assignment Progress v2
- Module-level progress tracking
- Time spent per module
- Resume position storage
- Flexible completion rules (ALL_MODULES/PERCENTAGE_BASED)
- Learner-only progress updates

### Enterprise Reporting
- Role-scoped report access
- Memory-efficient CSV generation (chunked processing)
- Background generation via Celery
- S3 storage with signed download URLs
- Audit logging for all report access

### Comprehensive Audit Logging
- All critical actions logged
- IP address and user agent tracking
- Organization-scoped audit trails
- Read-only admin interface
- Compliance-ready audit reports

## 🚀 Quick Start

### 1. Environment Setup
```bash
pip install -r requirements.txt
cp .env.example .env
# Configure your .env file
```

### 2. Database Setup
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

### 3. Start Services
```bash
# Django
python manage.py runserver

# Celery Worker
celery -A core worker -l info

# Redis (separate terminal)
redis-server
```

## 🔐 Security Implementation

### Queryset Filtering (Every ViewSet)
```python
def get_queryset(self):
    user = self.request.user
    if user.role == 'SUPER_ADMIN':
        return Model.objects.all()
    elif user.role == 'ADMIN':
        return Model.objects.filter(organization=user.organization)
    elif user.role == 'MANAGER':
        return Model.objects.filter(team=user.team)
    # ... role-specific filtering
```

### Object-Level Permissions
```python
def perform_update(self, serializer):
    obj = self.get_object()
    if self.request.user.role == 'EDUCATOR' and obj.created_by != self.request.user:
        raise PermissionDenied("You can only modify your own courses")
    serializer.save()
```

### Audit Logging
```python
AuditLog.log(
    actor=request.user,
    action='ASSIGNMENT_CREATED',
    obj=assignment,
    metadata={'course_title': assignment.course.title},
    request=request
)
```

## 📋 API Endpoints

### Authentication
- `POST /api/auth/login/` - JWT login
- `GET /api/auth/profile/` - User profile

### Invitations (Admin+)
- `GET /api/invitations/` - List invitations
- `POST /api/invitations/` - Send invitation
- `POST /api/invitations/{id}/resend/` - Resend invitation
- `POST /api/invitations/{id}/revoke/` - Revoke invitation
- `POST /api/invitations/accept/` - Accept invitation (public)

### Courses (Educator+)
- `GET /api/courses/` - List courses (role-filtered)
- `POST /api/courses/` - Create course
- `PUT /api/courses/{id}/` - Update course (ownership-checked)
- `DELETE /api/courses/{id}/` - Delete course (ownership-checked)

### Assignments (Manager+)
- `GET /api/assignments/` - List assignments (scope-filtered)
- `POST /api/assignments/` - Create assignment
- `POST /api/assignments/bulk_assign/` - Bulk assign course
- `POST /api/assignments/{id}/update_progress/` - Update progress (learner-only)
- `POST /api/assignments/{id}/reopen/` - Reopen assignment

### Reports (Manager+)
- `GET /api/reports/` - List reports (scope-filtered)
- `POST /api/reports/` - Generate report
- `GET /api/reports/{id}/download/` - Download report (permission-checked)

## 🗄️ Database Models

### Core Security Models
- **User**: Custom user with role hierarchy
- **Organization**: Multi-tenant isolation
- **Team**: Hierarchical team structure
- **AuditLog**: Comprehensive action logging

### Learning Models
- **Course**: Organization-scoped courses
- **CourseModule**: Course content sections
- **Assignment**: Learner-course assignments
- **AssignmentProgress**: Module-level progress tracking

### System Models
- **Invitation**: Token-based user registration
- **Report**: Background-generated analytics

## 🔧 Production Deployment

### Database Hardening
- Unique constraints on critical fields
- Performance indexes on query fields
- Check constraints for data validation
- Soft delete for audit trail preservation

### Memory Efficiency
- Iterator-based report generation
- Chunked CSV processing
- Select_related for query optimization
- Proper pagination on all list endpoints

### Security Measures
- JWT token authentication
- Role-based queryset filtering
- Object-level permission checks
- Comprehensive audit logging
- Organization/team isolation
- Input validation and sanitization

## 📈 Monitoring & Compliance

### Audit Trail
- All user actions logged with metadata
- IP address and user agent tracking
- Organization-scoped audit access
- Exportable audit reports for compliance

### Performance Monitoring
- Database query optimization
- Memory-efficient report generation
- Background job monitoring via Celery
- S3 integration for file storage

## 🚨 Security Validation

The system enforces security at multiple levels:

1. **Authentication**: JWT tokens with refresh rotation
2. **Authorization**: Role-based access with strict hierarchy
3. **Data Isolation**: Organization/team-scoped data access
4. **Audit Logging**: Complete action trail for compliance
5. **Input Validation**: Comprehensive data validation
6. **Permission Checks**: Both view-level and object-level

No cross-organization, cross-team, or cross-ownership data access is possible.

## 📞 Support

This is a production-ready enterprise system with:
- ✅ Strict role-based access control
- ✅ Multi-tenant data isolation  
- ✅ Comprehensive audit logging
- ✅ Memory-efficient operations
- ✅ Database hardening
- ✅ Security validation at all levels