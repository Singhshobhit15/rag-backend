from django.core.management.base import BaseCommand
from django.db import transaction
from accounts.models import User
from organizations.models import Team

class Command(BaseCommand):
    help = 'Create demo data for testing'

    def handle(self, *args, **options):
        with transaction.atomic():
            # Create superuser if not exists
            if not User.objects.filter(email='admin@example.com').exists():
                superuser = User.objects.create_superuser(
                    email='admin@example.com',
                    password='admin123',
                    full_name='Super Admin',
                    role='SUPER_ADMIN'
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Created superuser: {superuser.email}')
                )

            # Create demo team
            if not Team.objects.filter(name='Demo Team').exists():
                team = Team.objects.create(
                    name='Demo Team',
                    description='Demo team for testing',
                    created_by=User.objects.get(email='admin@example.com')
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Created team: {team.name}')
                )

            # Create demo users
            demo_users = [
                {
                    'email': 'admin@demo.com',
                    'full_name': 'Demo Admin',
                    'role': 'ADMIN',
                    'password': 'demo123'
                },
                {
                    'email': 'manager@demo.com',
                    'full_name': 'Demo Manager',
                    'role': 'MANAGER',
                    'password': 'demo123'
                },
                {
                    'email': 'educator@demo.com',
                    'full_name': 'Demo Educator',
                    'role': 'EDUCATOR',
                    'password': 'demo123'
                },
                {
                    'email': 'learner@demo.com',
                    'full_name': 'Demo Learner',
                    'role': 'LEARNER',
                    'password': 'demo123'
                }
            ]

            team = Team.objects.get(name='Demo Team')
            
            for user_data in demo_users:
                if not User.objects.filter(email=user_data['email']).exists():
                    user = User.objects.create_user(
                        email=user_data['email'],
                        full_name=user_data['full_name'],
                        role=user_data['role'],
                        team=team,
                        is_active=True
                    )
                    user.set_password(user_data['password'])
                    user.save()
                    
                    self.stdout.write(
                        self.style.SUCCESS(f'Created user: {user.email} ({user.role})')
                    )

            self.stdout.write(
                self.style.SUCCESS('Demo data setup completed!')
            )