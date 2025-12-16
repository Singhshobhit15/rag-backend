# Backend Architecture Overview

## 🏗️ System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Client Apps   │    │   API Gateway   │    │  Load Balancer  │
│  (Web/Mobile)   │◄──►│     (Nginx)     │◄──►│   (Optional)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Django + DRF Backend                        │
├─────────────────┬─────────────────┬─────────────────────────────┤
│   Auth Layer    │  Business Logic │      API Endpoints          │
│   (JWT + RBAC)  │   (Models)      │      (ViewSets)             │
└─────────────────┴─────────────────┴─────────────────────────────┘
                                │
                ┌───────────────┼───────────────┐
                ▼               ▼               ▼
    ┌─────────────────┐ ┌─────────────┐ ┌─────────────────┐
    │   PostgreSQL    │ │    Redis    │ │      AWS S3     │
    │   (Primary DB)  │ │ (Cache +    │ │  (File Storage) │
    │                 │ │  Celery)    │ │                 │
    └─────────────────┘ └─────────────┘ └─────────────────┘
                                │
                                ▼
                    ┌─────────────────┐
                    │  Celery Workers │
                    │ (Background     │
                    │  Jobs)          │
                    └─────────────────┘
                                │
                                ▼
                    ┌─────────────────┐
                    │  Future: RAG    │
                    │  Vector DB      │
                    │  (Pinecone/     │
                    │   OpenSearch)   │
                    └─────────────────┘
```

## 📁 Project Structure

```
Backend/
├── core/                      # Django project settings
│   ├── __init__.py
│   ├── settings.py           # Main configuration
│   ├── urls.py              # URL routing
│   ├── wsgi.py              # WSGI config
│   └── celery.py            # Celery configuration
│
├── accounts/                 # User management & auth
│   ├── models.py            # Custom User model
│   ├── views.py             # Auth endpoints
│   ├── serializers.py       # User serializers
│   ├── permissions.py       # Role-based permissions
│   ├── urls.py              # Auth routes
│   └── management/          # Custom commands
│       └── commands/
│           └── setup_demo_data.py
│
├── organizations/           # Team/org management
│   ├── models.py           # Team hierarchy
│   ├── views.py            # Team CRUD
│   ├── serializers.py      # Team serializers
│   └── urls.py             # Team routes
│
├── invitations/            # Invitation system
│   ├── models.py          # Invitation tokens
│   ├── views.py           # Invite endpoints
│   ├── serializers.py     # Invite serializers
│   ├── tasks.py           # Email sending
│   └── urls.py            # Invite routes
│
├── courses/               # Course management
│   ├── models.py         # Course & Module models
│   ├── views.py          # Course CRUD
│   ├── serializers.py    # Course serializers
│   └── urls.py           # Course routes
│
├── assignments/          # Assignment tracking
│   ├── models.py        # Assignment & progress
│   ├── views.py         # Assignment endpoints
│   ├── serializers.py   # Assignment serializers
│   └── urls.py          # Assignment routes
│
├── resources/           # File management
│   ├── models.py       # S3 resource metadata
│   ├── views.py        # File upload/download
│   ├── serializers.py  # Resource serializers
│   └── urls.py         # Resource routes
│
├── reports/            # Report generation
│   ├── models.py      # Report metadata
│   ├── views.py       # Report endpoints
│   ├── serializers.py # Report serializers
│   ├── tasks.py       # CSV generation
│   └── urls.py        # Report routes
│
├── requirements.txt    # Python dependencies
├── .env.example       # Environment template
├── start.py          # Setup automation
├── README.md         # Documentation
└── ARCHITECTURE.md   # This file
```

## 🔐 Security Architecture

### Authentication Flow
```
1. User Login → JWT Token Generated
2. Token Stored in Client
3. API Requests → Token Validation
4. Role-Based Access Control
5. Token Refresh on Expiry
```

### Role Hierarchy
```
SUPER_ADMIN (Level 5)
    ├── Full system access
    ├── Create/manage Admins
    └── System configuration

ADMIN (Level 4)
    ├── Organization management
    ├── Team management
    ├── Invite Manager/Educator/Learner
    └── View all reports

MANAGER (Level 3)
    ├── Team-scoped access
    ├── Assign training
    ├── Generate reports
    └── Invite Learners

EDUCATOR (Level 2)
    ├── Create/manage courses
    ├── Assign courses
    ├── View learner progress
    └── Upload resources

LEARNER (Level 1)
    ├── Access assigned courses
    ├── Track own progress
    └── Download resources
```

## 🗄️ Database Schema

### Core Tables
- **accounts_user** - Custom user with roles
- **organizations_team** - Hierarchical teams
- **invitations_invitation** - Token-based invites

### Learning Tables
- **courses_course** - Course metadata
- **courses_coursemodule** - Course content sections
- **assignments_assignment** - Course assignments
- **resources_resource** - S3 file metadata
- **reports_report** - Generated report metadata

## 🔄 Background Jobs (Celery)

### Current Tasks
1. **send_invitation_email** - Email new user invitations
2. **generate_report** - Create CSV reports and upload to S3

### Future Tasks (RAG Integration)
1. **process_document_embeddings** - Generate embeddings for uploaded content
2. **update_vector_index** - Sync with vector database
3. **generate_course_content** - AI-powered course creation
4. **semantic_search_index** - Update search indices

## 📊 API Design Patterns

### RESTful Endpoints
```
GET    /api/resource/           # List resources
POST   /api/resource/           # Create resource
GET    /api/resource/{id}/      # Get specific resource
PUT    /api/resource/{id}/      # Update resource
DELETE /api/resource/{id}/      # Delete resource
```

### Custom Actions
```
POST /api/assignments/bulk-assign/     # Bulk operations
POST /api/assignments/{id}/progress/   # Progress updates
POST /api/resources/presigned-url/     # S3 upload URLs
GET  /api/reports/{id}/download/       # File downloads
```

### Filtering & Pagination
- Django Filter Backend for query filtering
- Page-based pagination (20 items per page)
- Search functionality on relevant fields

## 🚀 Deployment Architecture

### Development
```
Django Dev Server (8000) + Redis + PostgreSQL + Celery Worker
```

### Production
```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│    Nginx    │    │  Gunicorn   │    │ PostgreSQL  │
│ (Reverse    │◄──►│  (WSGI)     │◄──►│ (Primary)   │
│  Proxy)     │    │             │    │             │
└─────────────┘    └─────────────┘    └─────────────┘
                           │
                           ▼
                   ┌─────────────┐    ┌─────────────┐
                   │   Redis     │    │   AWS S3    │
                   │ (Cache +    │    │ (Files +    │
                   │  Celery)    │    │  Reports)   │
                   └─────────────┘    └─────────────┘
                           │
                           ▼
                   ┌─────────────┐
                   │   Celery    │
                   │  Workers    │
                   │ (Background)│
                   └─────────────┘
```

## 🔮 Future RAG Integration

### Phase 1: Document Processing
- Add embeddings table to store vector representations
- Implement document chunking and embedding generation
- Set up vector database (Pinecone/OpenSearch/Qdrant)

### Phase 2: Semantic Search
- Replace basic search with semantic similarity
- Add context-aware course recommendations
- Implement intelligent content discovery

### Phase 3: AI Content Generation
- Course outline generation from topics
- Automatic quiz/assessment creation
- Personalized learning path recommendations

### Phase 4: Advanced RAG Features
- Multi-modal content understanding (text, images, videos)
- Real-time Q&A with course content
- Intelligent progress insights and recommendations

## 🛠️ Development Guidelines

### Code Organization
- Each app handles a specific domain
- Models define business logic
- Serializers handle data validation
- Views implement API endpoints
- Permissions enforce access control

### Testing Strategy
- Unit tests for models and business logic
- Integration tests for API endpoints
- End-to-end tests for critical user flows
- Performance tests for database queries

### Performance Considerations
- Database query optimization with select_related/prefetch_related
- Redis caching for frequently accessed data
- Celery for long-running operations
- S3 presigned URLs for direct file uploads/downloads