from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from properties.models import Room, Notification
from accounts.models import Profile

class Command(BaseCommand):
    help = 'Send rent due reminders to students'
    
    def handle(self, *args, **options):
        today = timezone.now().date()
        self.stdout.write(f"Checking rent reminders for {today}")
        
        rooms_with_tenants = Room.objects.filter(tenants__isnull=False).distinct()
        
        for room in rooms_with_tenants:
            due_date = room.get_next_rent_due_date()
            reminder_date = due_date - timedelta(days=room.rent_notification_days)
            
            if today == reminder_date:
                self.stdout.write(f"Sending reminders for {room.name} (due: {due_date})")
                
                for student in room.tenants.all():
                    # Check if reminder already sent
                    existing_reminder = Notification.objects.filter(
                        user=student,
                        notification_type='rent_reminder',
                        room=room,
                        created_at__date=today
                    ).exists()
                    
                    if not existing_reminder:
                        Notification.objects.create(
                            user=student,
                            notification_type='rent_reminder',
                            title=f'Rent Due Soon - {room.name}',
                            message=f'Rent of ${room.price} for {room.name} at {room.property.title} is due on {due_date.strftime("%B %d, %Y")}.',
                            property=room.property,
                            room=room
                        )
                        self.stdout.write(f"  - Sent to {student.user.username}")
        
        self.stdout.write(self.style.SUCCESS('Rent reminder check completed'))