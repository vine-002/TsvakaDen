from django.db import models
from django.utils import timezone
from datetime import datetime
import calendar
from accounts.models import Profile


class Property(models.Model):
    landlord = models.ForeignKey(Profile, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    address = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    main_photo = models.ImageField(upload_to='properties/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    distance_to_uni = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    house_rules = models.TextField(blank=True)

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
    ]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')

    def __str__(self):
        return self.title


class Room(models.Model):
    property = models.ForeignKey(Property, related_name='rooms', on_delete=models.CASCADE)
    name = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    monthly_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0,
        help_text="Monthly rent for long-term stays"
    )
    daily_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0,
        help_text="Daily rate for short-term stays"
    )
    is_available = models.BooleanField(default=True)
    tenants = models.ManyToManyField(Profile, blank=True, related_name='rooms')
    capacity = models.PositiveIntegerField(default=1)
    min_stay_days = models.PositiveIntegerField(default=1, help_text="Minimum stay in days for short-term")
    max_stay_days = models.PositiveIntegerField(default=90, help_text="Maximum stay in days for short-term")
    long_term_available = models.BooleanField(default=True, help_text="Available for long-term rentals")
    short_term_available = models.BooleanField(default=True, help_text="Available for short-term rentals")

    def __str__(self):
        return f"{self.property.title} - {self.name}"

    def is_full(self):
        return self.tenants.count() >= self.capacity

    def get_available_spots(self):
        return self.capacity - self.tenants.count()
    
    def calculate_short_term_rent(self, days):
        """Calculate total rent for short-term stay"""
        daily_rate = self.daily_price if self.daily_price else self.price / 30
        return daily_rate * days
    
    def calculate_long_term_rent(self, months=1):
        """Calculate total rent for long-term stay"""
        monthly_rate = self.monthly_price if self.monthly_price else self.price
        return monthly_rate * months


class RentalPeriod(models.Model):
    RENTAL_TYPES = [
        ('short_term', 'Short Term (Daily)'),
        ('long_term', 'Long Term (Monthly)'),
    ]
    
    student = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='rental_periods')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='rental_periods')
    rental_type = models.CharField(max_length=20, choices=RENTAL_TYPES, default='short_term')
    start_date = models.DateField(default=timezone.now)
    end_date = models.DateField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Total rent amount")
    is_active = models.BooleanField(default=True)
    total_days = models.PositiveIntegerField(null=True, blank=True, help_text="Total days for short-term rental")
    monthly_rent = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Monthly rent for long-term")
    rent_due_day = models.PositiveIntegerField(default=1, help_text="Day of month when rent is due")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        if self.rental_type == 'short_term':
            return f"{self.student.user.username} - {self.room.name} ({self.total_days} days)"
        else:
            return f"{self.student.user.username} - {self.room.name} (Monthly)"
    
    def actual_duration_days(self):
        """Calculate actual duration in days"""
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days
        return self.total_days or 0
    
    def days_remaining(self):
        """Calculate days remaining in rental period"""
        today = timezone.now().date()
        if today > self.end_date:
            return 0
        return (self.end_date - today).days
    
    def is_expired(self):
        """Check if rental period has ended"""
        return timezone.now().date() > self.end_date
    
    def get_rental_status(self):
        """Get human-readable rental status"""
        if not self.is_active:
            return "Completed"
        today = timezone.now().date()
        if today > self.end_date:
            return "Overdue"
        elif today >= self.start_date:
            return "Active"
        else:
            return "Upcoming"
    
    def is_completed(self):
        """Check if this rental period is completed"""
        return not self.is_active or timezone.now().date() > self.end_date
    
    def progress_percentage(self):
        """Progress percentage for current stays"""
        if not self.is_active:
            return 100
        total_days = self.actual_duration_days()
        if total_days == 0:
            return 0
        days_passed = (timezone.now().date() - self.start_date).days
        return min(100, max(0, int((days_passed / total_days) * 100)))
    
    def get_average_monthly_cost(self):
        """Calculate average monthly cost"""
        duration_months = self.actual_duration_days() / 30.0
        if duration_months > 0:
            return round(self.total_amount / duration_months, 2)
        return self.total_amount
    
    def get_next_rent_due_date(self):
        """Calculate next rent due date for long-term rentals"""
        if self.rental_type != 'long_term':
            return None
            
        today = timezone.now().date()
        year = today.year
        month = today.month
        
        try:
            due_date = datetime(year, month, self.rent_due_day).date()
        except ValueError:
            last_day = calendar.monthrange(year, month)[1]
            due_date = datetime(year, month, min(self.rent_due_day, last_day)).date()
        
        if due_date < today:
            if month == 12:
                due_date = datetime(year + 1, 1, self.rent_due_day).date()
            else:
                due_date = datetime(year, month + 1, self.rent_due_day).date()
                
        return due_date
    
    def days_until_next_rent(self):
        """Calculate days until next rent payment is due"""
        if self.rental_type != 'long_term':
            return None
            
        next_due_date = self.get_next_rent_due_date()
        if next_due_date:
            return (next_due_date - timezone.now().date()).days
        return None
    
    def get_rental_type_display_short(self):
        """Get shortened rental type display"""
        return "Short Term" if self.rental_type == 'short_term' else "Long Term"
    
    def can_extend(self):
        """Check if rental period can be extended"""
        if not self.is_active:
            return False
        return self.days_remaining() <= 30
    
    def calculate_extension_cost(self, extra_days):
        """Calculate cost for extending rental period"""
        if self.rental_type == 'short_term':
            daily_rate = self.total_amount / self.total_days
            return daily_rate * extra_days
        else:
            daily_rate = self.monthly_rent / 30 if self.monthly_rent else 0
            return daily_rate * extra_days
    
    @classmethod
    def get_student_statistics(cls, student_profile):
        """Get comprehensive statistics for a student"""
        rentals = cls.objects.filter(student=student_profile)
        
        total_stays = rentals.count()
        active_stays = rentals.filter(is_active=True).count()
        completed_stays = rentals.filter(is_active=False).count()
        
        total_rent_paid = rentals.aggregate(
            total=models.Sum('total_amount')
        )['total'] or 0
        
        if completed_stays > 0:
            completed_rentals = rentals.filter(is_active=False)
            total_days = sum(rental.actual_duration_days() for rental in completed_rentals)
            avg_stay_duration = total_days // completed_stays
        else:
            avg_stay_duration = 0
        
        most_recent = rentals.first()
        
        return {
            'total_stays': total_stays,
            'active_stays': active_stays,
            'completed_stays': completed_stays,
            'total_rent_paid': total_rent_paid,
            'avg_stay_duration': avg_stay_duration,
            'most_recent_stay': most_recent,
        }
    
    @property
    def is_overdue(self):
        """Check if rent is overdue for long-term rentals"""
        if self.rental_type != 'long_term':
            return False
        next_due = self.get_next_rent_due_date()
        return next_due and timezone.now().date() > next_due
    
    def mark_as_completed(self):
        """Mark rental period as completed"""
        self.is_active = False
        self.save()
    
    def get_detailed_info(self):
        """Get comprehensive information about the rental period"""
        return {
            'property_title': self.room.property.title,
            'room_name': self.room.name,
            'address': self.room.property.address,
            'duration_days': self.actual_duration_days(),
            'days_remaining': self.days_remaining(),
            'progress_percentage': self.progress_percentage(),
            'rental_status': self.get_rental_status(),
            'rental_type': self.get_rental_type_display_short(),
            'total_paid': self.total_amount,
            'monthly_rate': self.monthly_rent,
            'next_rent_due': self.get_next_rent_due_date(),
            'days_until_rent': self.days_until_next_rent(),
            'can_extend': self.can_extend(),
            'is_overdue': self.is_overdue,
        }


class Watchlist(models.Model):
    student = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='watchlist')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='watched_by')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['student', 'property']
        verbose_name_plural = 'Watchlist'
    
    def __str__(self):
        return f"{self.student.user.username} watching {self.property.title}"


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('assigned', 'Assigned to Room'),
        ('unassigned', 'Unassigned from Room'),
        ('room_available', 'Room Available'),
        ('roommate_joined', 'Roommate Joined'),
        ('roommate_left', 'Roommate Left'),
        ('rent_reminder', 'Rent Due Reminder'),
        ('new_message', 'New Message'),
        ('new_property', 'New Property'),
        ('price_drop', 'Price Drop'),
        ('general', 'General'),
    ]
    
    user = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    property = models.ForeignKey(Property, on_delete=models.CASCADE, null=True, blank=True)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.user.username} - {self.title}"


class Message(models.Model):
    """Individual message between users"""
    sender = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='received_messages')
    related_property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='messages', null=True, blank=True)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='messages', null=True, blank=True)
    subject = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.sender.user.username} to {self.recipient.user.username}: {self.content[:50]}"
    
    def mark_as_read(self):
        self.is_read = True
        self.save()
    
    @property
    def is_from_student(self):
        """Check if message is from a student"""
        return self.sender.role == 'student'
    
    @property
    def is_from_landlord(self):
        """Check if message is from a landlord"""
        return self.sender.role == 'landlord'


class Conversation(models.Model):
    """Group messages between two users about a specific topic"""
    participant1 = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='conversations_as_participant1')
    participant2 = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='conversations_as_participant2')
    related_property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='conversations', null=True, blank=True)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='conversations', null=True, blank=True)
    last_message = models.ForeignKey(Message, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-updated_at']
        unique_together = ['participant1', 'participant2', 'related_property', 'room']
    
    def __str__(self):
        return f"Conversation between {self.participant1.user.username} and {self.participant2.user.username}"
    
    def get_other_participant(self, user_profile):
        """Get the other person in conversation"""
        if user_profile == self.participant1:
            return self.participant2
        return self.participant1
    
    def get_unread_count(self, user_profile):
        """Count unread messages for a user"""
        return Message.objects.filter(
            recipient=user_profile,
            sender=self.get_other_participant(user_profile),
            related_property=self.related_property,
            room=self.room,
            is_read=False
        ).count()
    
    def get_messages(self):
        """Get all messages in this conversation"""
        return Message.objects.filter(
            sender__in=[self.participant1, self.participant2],
            recipient__in=[self.participant1, self.participant2],
            related_property=self.related_property,
            room=self.room
        ).order_by('created_at')
    
    def add_message(self, sender, content, subject=""):
        """Add a message to this conversation"""
        recipient = self.get_other_participant(sender)
        
        message = Message.objects.create(
            sender=sender,
            recipient=recipient,
            related_property=self.related_property,
            room=self.room,
            subject=subject,
            content=content
        )
        
        self.last_message = message
        self.save()
        
        Notification.objects.create(
            user=recipient,
            notification_type='new_message',
            title='New Message',
            message=f'You have a new message from {sender.user.get_full_name() or sender.user.username}',
            property=self.related_property,
            room=self.room,
            is_read=False
        )
        
        return message

class BookingRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ]
    RENTAL_TYPES = [
        ('short_term', 'Short Term (Daily)'),
        ('long_term', 'Long Term (Monthly)'),
    ]

    student = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='booking_requests')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='booking_requests')
    rental_type = models.CharField(max_length=20, choices=RENTAL_TYPES, default='short_term')
    move_in_date = models.DateField()
    move_out_date = models.DateField(null=True, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    landlord_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student.user.username} -> {self.room} ({self.status})"
