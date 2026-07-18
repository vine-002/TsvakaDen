from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.db import models
from django.core.mail import send_mail
from django.conf import settings
from decimal import Decimal, InvalidOperation
from .models import BookingRequest, Property, Room, Watchlist, Notification, RentalPeriod
from .forms import PropertyForm
from accounts.models import Profile
import calendar

def list_properties(request):
    props = Property.objects.filter(status='active').order_by('-created_at')

    min_rent = request.GET.get('min_rent', '').strip()
    max_rent = request.GET.get('max_rent', '').strip()
    max_distance = request.GET.get('max_distance', '').strip()
    capacity = request.GET.get('capacity', '').strip()

    if min_rent:
        try:
            props = props.filter(price__gte=Decimal(min_rent))
        except (InvalidOperation, ValueError):
            messages.error(request, "Minimum rent must be a number.")
            min_rent = ''

    if max_rent:
        try:
            props = props.filter(price__lte=Decimal(max_rent))
        except (InvalidOperation, ValueError):
            messages.error(request, "Maximum rent must be a number.")
            max_rent = ''

    if max_distance:
        try:
            props = props.filter(distance_to_uni__lte=Decimal(max_distance))
        except (InvalidOperation, ValueError):
            messages.error(request, "Distance must be a number.")
            max_distance = ''

    if capacity:
        try:
            cap = int(capacity)
            if cap >= 4:
                # "4+" bucket covers shared rooms/dorms with larger capacity
                props = props.filter(rooms__capacity__gte=4, rooms__is_available=True)
            else:
                props = props.filter(rooms__capacity=cap, rooms__is_available=True)
        except ValueError:
            capacity = ''

    props = props.distinct()

    # Add helper attribute for availability so templates stay simple
    for p in props:
        p.has_available_rooms = p.rooms.filter(is_available=True).exists()

    context = {
        'properties': props,
        'filters': {
            'min_rent': min_rent,
            'max_rent': max_rent,
            'max_distance': max_distance,
            'capacity': capacity,
        },
    }
    return render(request, 'properties/list.html', context)


def property_detail(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    
    # Calculate statistics
    total_rooms = prop.rooms.count()
    available_rooms = prop.rooms.filter(is_available=True).count()
    total_tenants = sum(room.tenants.count() for room in prop.rooms.all())
    occupied_rooms = total_rooms - available_rooms
    
    # Check if current user is the landlord
    is_landlord = request.user.is_authenticated and hasattr(request.user, 'profile') and request.user.profile == prop.landlord
    
    context = {
        'property': prop,
        'total_rooms': total_rooms,
        'available_rooms': available_rooms,
        'total_tenants': total_tenants,
        'occupied_rooms': occupied_rooms,
        'is_landlord': is_landlord,
    }
    
    # Use different templates based on user role
    if is_landlord:
        return render(request, 'properties/detail_landlord.html', context)
    else:
        return render(request, 'properties/detail_student.html', context)


@login_required
def add_property(request):
    profile = request.user.profile
    if profile.role != 'landlord':
        messages.error(request, "Only landlords can list properties.")
        return redirect('properties:list')
    if profile.verification_status != 'verified':
        if profile.verification_status == 'pending':
            messages.warning(request, "Your account is under review. You can list properties once verified.")
        elif profile.verification_status == 'rejected':
            messages.error(request, "Your verification was rejected. Please resubmit your documents.")
        else:
            messages.warning(request, "You need to verify your identity before listing a property.")
        return redirect('accounts:submit_verification')
    # original function continues below
    if request.method == 'POST':
        form = PropertyForm(request.POST, request.FILES)
        if form.is_valid():
            property_obj = form.save(commit=False)
            property_obj.landlord = request.user.profile
            property_obj.status = 'draft'
            property_obj.save()
            messages.info(request, "Property saved as draft. Now add rooms.")
            return redirect('properties:add_room', property_id=property_obj.id)
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PropertyForm()
    return render(request, 'properties/add.html', {'form': form})


@login_required
def add_room(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id, landlord__user=request.user)

    if request.method == 'POST':
        name = request.POST.get('name')
        price = request.POST.get('price')
        capacity = request.POST.get('capacity')
        action = request.POST.get('action')  # Get which button was clicked

        # Validate required fields
        if not name or not price or not capacity:
            messages.error(request, "Please fill in all required fields.")
            return render(request, 'properties/add_room.html', {'property': property_obj})

        # Create the room
        Room.objects.create(
            property=property_obj,
            name=name,
            price=price,
            capacity=capacity
        )

        # Mark property as active once at least one room exists
        if property_obj.rooms.exists():
            property_obj.status = 'active'
            property_obj.save()

        messages.success(request, f"Room '{name}' added to {property_obj.title}.")
        
        # Determine where to redirect based on which button was clicked
        if action == 'add_another':
            return redirect('properties:add_room', property_id=property_obj.id)
        else:  # 'finish' or any other case
            return redirect('properties:detail', pk=property_obj.id)

    return render(request, 'properties/add_room.html', {'property': property_obj})

# NOTIFICATION HELPER FUNCTIONS
def notify_assignment(student, room):
    """Original assignment notification (keep for compatibility)"""
    Notification.objects.create(
        user=student,
        notification_type='assigned',
        title=f'Assigned to {room.name}',
        message=f'You have been assigned to {room.name} at {room.property.title}.',
        property=room.property,
        room=room
    )

def notify_unassignment(student, room):
    """Notify student when they are unassigned from a room"""
    Notification.objects.create(
        user=student,
        notification_type='unassigned',
        title=f'Unassigned from {room.name}',
        message=f'You have been unassigned from {room.name} at {room.property.title}.',
        property=room.property,
        room=room
    )

def notify_watchlist(property_obj):
    """Notify all students watching this property when rooms become available"""
    watchlist_users = Watchlist.objects.filter(property=property_obj).select_related('student__user')
    
    
    for watchlist_item in watchlist_users:
        student = watchlist_item.student
        
        Notification.objects.create(
            user=student,
            notification_type='room_available',
            title=f'Room Available at {property_obj.title}',
            message=f'A room has become available at {property_obj.title}. Check it out now!',
            property=property_obj
        )
        
        # Email notification
        try:
            send_mail(
                f'Room Available at {property_obj.title} - TsvakaDen',
                f'Hello {student.user.username},\n\n'
                f'Great news! A room has become available at {property_obj.title}.\n'
                f'Address: {property_obj.address}\n'
                f'Price: ${property_obj.price}/month\n\n'
                f'Check it out now: http://127.0.0.1:8000/properties/{property_obj.id}/\n\n'
                f'Best regards,\nTsvakaDen Team',
                settings.DEFAULT_FROM_EMAIL,
                [student.user.email],
                fail_silently=True,
            )
        except Exception:
            pass

# NOTIFICATION VIEWS
@login_required
def notifications_list(request):
    """View all notifications for the current user"""
    
    # Check profile
    if not hasattr(request.user, 'profile'):
        notifications = []
    else:
        
        # Query notifications
        notifications = Notification.objects.filter(user=request.user.profile)

    # Calculate unread count
    unread_count = notifications.filter(is_read=False).count() if hasattr(request.user, 'profile') else 0
    
    
    return render(request, 'properties/notifications.html', {
        'notifications': notifications,
        'unread_count': unread_count
    })

@login_required
def mark_notification_read(request, notification_id):
    """Mark a notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user.profile)
    notification.is_read = True
    notification.save()
    
    return redirect('properties:notifications')


@login_required
def mark_all_notifications_read(request):
    """Mark all notifications as read"""
    Notification.objects.filter(user=request.user.profile, is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect('properties:notifications')


@login_required
def notification_badge(request):
    """API endpoint to get unread notification count (for AJAX)"""
    if hasattr(request.user, 'profile'):
        unread_count = Notification.objects.filter(user=request.user.profile, is_read=False).count()
        return JsonResponse({'unread_count': unread_count})
    return JsonResponse({'unread_count': 0})

def notify_roommate_joined(new_student, room, existing_tenants, duration_info=None, end_date=None):
    """Notify existing tenants when a new roommate joins"""
    
    for tenant in existing_tenants:
        if tenant != new_student:
            # Build message based on available info
            if duration_info and end_date:
                message = f'{new_student.user.username} has been assigned to your room {room.name} {duration_info} (until {end_date}).'
            else:
                message = f'{new_student.user.username} has been assigned to your room {room.name}.'
            
            Notification.objects.create(
                user=tenant,
                notification_type='roommate_joined',
                title=f'New Roommate in {room.name}',
                message=message,
                property=room.property,
                room=room
            )


def notify_roommate_left(left_student, room, remaining_tenants):
    """Notify remaining tenants when a roommate leaves"""
    
    for tenant in remaining_tenants:
        Notification.objects.create(
            user=tenant,
            notification_type='roommate_left',
            title=f'Roommate Left {room.name}',
            message=f'{left_student.user.get_full_name() or left_student.user.username} has been unassigned from your room {room.name} at {room.property.title}.',
            property=room.property,
            room=room
        )

from datetime import datetime, timedelta
from django.utils import timezone

def notify_rent_reminder(student, room, due_date):
    """Notify student about upcoming rent payment"""
    Notification.objects.create(
        user=student,
        notification_type='rent_reminder',
        title=f'Rent Due Soon - {room.name}',
        message=f'Rent of ${room.price} for {room.name} at {room.property.title} is due on {due_date.strftime("%B %d, %Y")}. Please make your payment.',
        property=room.property,
        room=room
    )

def schedule_rent_reminder(student, room):
    """Schedule rent reminder for a student"""
    from datetime import datetime, timedelta
    
    due_date = room.get_next_rent_due_date()
    reminder_date = due_date - timedelta(days=room.rent_notification_days)
    
    
    # For now, we'll create the notification immediately for testing
    # In production, you'd use Celery or Django Background Tasks to schedule this
    notify_rent_reminder(student, room, due_date)
    
    # You can also create a RentReminder model to track scheduled reminders
    # RentReminder.objects.create(student=student, room=room, due_date=due_date, reminder_date=reminder_date)


@login_required
def student_search(request, room_id):
    """Lightweight JSON search used by the assign-room autocomplete.

    Only returns a handful of matches instead of shipping every student in
    the system to the browser — this is what actually keeps the assign-room
    page fast as the user base grows, regardless of how efficient the query
    itself is.
    """
    # Confirm the requester actually owns this room, same check as assign_room.
    get_object_or_404(Room, id=room_id, property__landlord__user=request.user)

    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})

    students = (
        Profile.objects.filter(role='student')
        .filter(
            models.Q(user__username__icontains=query)
            | models.Q(user__email__icontains=query)
            | models.Q(user__first_name__icontains=query)
            | models.Q(user__last_name__icontains=query)
        )
        .select_related('user')
        .order_by('user__username')[:15]
    )

    results = [
        {
            'id': s.id,
            'label': f"{s.user.get_full_name() or s.user.username} ({s.user.email})",
        }
        for s in students
    ]
    return JsonResponse({'results': results})


@login_required
def assign_room(request, room_id):
    room = get_object_or_404(Room, id=room_id, property__landlord__user=request.user)

    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        rental_type = request.POST.get('rental_type', 'short_term')
        
        student = get_object_or_404(Profile, id=student_id, role='student')

        # Check if room is available for requested rental type
        if rental_type == 'long_term' and not room.long_term_available:
            messages.error(request, "This room is not available for long-term rentals.")
            return redirect('properties:assign_room', room_id=room.id)
        elif rental_type == 'short_term' and not room.short_term_available:
            messages.error(request, "This room is not available for short-term rentals.")
            return redirect('properties:assign_room', room_id=room.id)

        # Check if room is full
        if room.is_full():
            messages.error(request, f"{room.name} is already at full capacity ({room.capacity} tenants).")
            return redirect('properties:assign_room', room_id=room.id)

        # Process based on rental type
        if rental_type == 'short_term':
            return handle_short_term_assignment(request, room, student)
        else:
            return handle_long_term_assignment(request, room, student)

    today = timezone.now().date()
    max_date = today + timedelta(days=365)

    return render(request, 'properties/assign_room.html', {
        'room': room,
        'today': today.strftime('%Y-%m-%d'),
        'max_date': max_date.strftime('%Y-%m-%d'),
    })

def notify_short_term_assignment(student, room, rental_days, total_rent, end_date):
    """Notify student about short-term assignment"""
    Notification.objects.create(
        user=student,
        notification_type='assigned',
        title=f'Short-term Assignment - {room.name}',
        message=f'You have been assigned to {room.name} for {rental_days} days (until {end_date}). Total rent: ${total_rent}. Daily rate: ${room.daily_price if room.daily_price else room.price/30}.',
        property=room.property,
        room=room
    )

def notify_long_term_assignment(student, room, monthly_rent, total_rent, end_date, rent_due_day):
    """Notify student about long-term assignment"""
    Notification.objects.create(
        user=student,
        notification_type='assigned',
        title=f'Long-term Assignment - {room.name}',
        message=f'You have been assigned to {room.name} for long-term (until {end_date}). Monthly rent: ${monthly_rent}. Rent due on {rent_due_day} of each month. First payment: ${total_rent}.',
        property=room.property,
        room=room
    )

def schedule_short_term_reminder(student, room, end_date):
    """Schedule reminder for short-term rental ending"""
    # For testing - create immediately
    Notification.objects.create(
        user=student,
        notification_type='rental_ending',
        title=f'Short-term Rental Ending - {room.name}',
        message=f'Your short-term rental at {room.name} ends on {end_date}. Please prepare for check-out.',
        property=room.property,
        room=room
    )


def schedule_long_term_reminders(student, room, rent_due_day):
    """Schedule rent reminders for long-term rental"""
    try:
        # Get the active rental period
        rental_period = RentalPeriod.objects.filter(student=student, room=room, is_active=True).first()
        if rental_period:
            due_date = rental_period.get_next_rent_due_date()
            
            # Create immediate reminder for first payment
            Notification.objects.create(
                user=student,
                notification_type='rent_reminder',
                title=f'Rent Due - {room.name}',
                message=f'Rent of ${room.monthly_price if room.monthly_price else room.price} for {room.name} is due on {due_date}. Please make your payment.',
                property=room.property,
                room=room
            )
    except Exception:
        pass

def handle_short_term_assignment(request, room, student):
    """Handle short-term rental assignment"""
    rental_days = int(request.POST.get('rental_days', room.min_stay_days))
    start_date_str = request.POST.get('start_date')

    # Validate rental days
    if rental_days < room.min_stay_days:
        messages.error(request, f"Minimum stay is {room.min_stay_days} days.")
        return redirect('properties:assign_room', room_id=room.id)
    
    if rental_days > room.max_stay_days:
        messages.error(request, f"Maximum stay is {room.max_stay_days} days.")
        return redirect('properties:assign_room', room_id=room.id)

    # Calculate dates
    if start_date_str:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    else:
        start_date = timezone.now().date()
    
    end_date = start_date + timedelta(days=rental_days)

    # Check for overlapping rentals
    overlapping_rentals = RentalPeriod.objects.filter(
        student=student,
        end_date__gte=start_date,
        start_date__lte=end_date,
        is_active=True
    )
    
    if overlapping_rentals.exists():
        messages.error(request, f"{student.user.username} already has a rental during this period.")
        return redirect('properties:assign_room', room_id=room.id)

    # Calculate total rent
    total_rent = room.calculate_short_term_rent(rental_days)
    

    # Store state before assignment
    existing_tenants_before = list(room.tenants.all())
    
    # Create rental period (separate from the tenants M2M)
    rental_period = RentalPeriod.objects.create(
        student=student,
        room=room,
        rental_type='short_term',
        start_date=start_date,
        end_date=end_date,
        total_days=rental_days,
        total_amount=total_rent
    )
    
    # ALSO add to tenants M2M (for backward compatibility)
    room.tenants.add(student)
    room.is_available = room.tenants.count() < room.capacity
    room.save()

    # Send notifications - FIXED: Use correct number of arguments
    notify_short_term_assignment(student, room, rental_days, total_rent, end_date)
    
    if existing_tenants_before:
        notify_roommate_joined(student, room, existing_tenants_before, f"for {rental_days} days", end_date)
    
    schedule_short_term_reminder(student, room, end_date)

    messages.success(request, f"{student.user.username} assigned to {room.name} for {rental_days} days. Total: ${total_rent}")
    return redirect('properties:detail', pk=room.property.pk)

def handle_long_term_assignment(request, room, student):
    """Handle long-term rental assignment"""
    rent_due_day = int(request.POST.get('rent_due_day', 1))
    start_date_str = request.POST.get('start_date')
    initial_months = int(request.POST.get('initial_months', 1))

    # Calculate dates
    if start_date_str:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    else:
        start_date = timezone.now().date()
    
    # Calculate end date (add months)
    year = start_date.year
    month = start_date.month + initial_months
    if month > 12:
        year += (month - 1) // 12
        month = ((month - 1) % 12) + 1
    
    # Get last day of target month
    last_day = calendar.monthrange(year, month)[1]
    end_date = datetime(year, month, min(start_date.day, last_day)).date()

    # Calculate total rent
    monthly_rent = room.monthly_price if room.monthly_price else room.price
    total_rent = room.calculate_long_term_rent(initial_months)
    

    # Store state before assignment
    existing_tenants_before = list(room.tenants.all())
    
    # Create rental period
    rental_period = RentalPeriod.objects.create(
        student=student,
        room=room,
        rental_type='long_term',
        start_date=start_date,
        end_date=end_date,
        total_amount=total_rent,
        monthly_rent=monthly_rent,
        rent_due_day=rent_due_day
    )
    
    # Assign student to room
    room.tenants.add(student)
    room.is_available = room.tenants.count() < room.capacity
    room.save()

    # Send notifications - FIXED: Use correct number of arguments
    notify_long_term_assignment(student, room, monthly_rent, total_rent, end_date, rent_due_day)
    
    if existing_tenants_before:
        notify_roommate_joined(student, room, existing_tenants_before, "for long-term stay", end_date)
    
    schedule_long_term_reminders(student, room, rent_due_day)

    messages.success(request, f"{student.user.username} assigned to {room.name} for long-term. Monthly: ${monthly_rent}")
    return redirect('properties:detail', pk=room.property.pk)

@login_required
def unassign_room(request, room_id, student_id):
    room = get_object_or_404(Room, id=room_id, property__landlord__user=request.user)
    student = get_object_or_404(Profile, id=student_id, role='student')

    if student in room.tenants.all():
        # Store state before unassignment
        was_full_before = room.tenants.count() >= room.capacity
        existing_tenants_before = list(room.tenants.all())  # Get all tenants BEFORE unassignment
        
        
        room.tenants.remove(student)
        
        # Update room availability
        room.is_available = room.tenants.count() < room.capacity
        room.save()
        
        # Get remaining tenants AFTER unassignment (convert to list)
        remaining_tenants = list(room.tenants.all())
        
        # NOTIFY THE STUDENT THEY WERE UNASSIGNED
        notify_unassignment(student, room)
        
        # NOTIFY REMAINING ROOMMATES ABOUT ROOMMATE LEAVING
        if remaining_tenants:  # If there are still tenants left in the room
            notify_roommate_left(student, room, remaining_tenants)
        
        # Notify watchlist if room became available
        if was_full_before and room.is_available:
            notify_watchlist(room.property)
        
        messages.success(request, f"{student.user.username} has been unassigned from {room.name}.")
    else:
        messages.warning(request, f"{student.user.username} is not assigned to {room.name}.")

    return redirect('properties:detail', pk=room.property.pk)


# WATCHLIST VIEWS
@login_required
def add_to_watchlist(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id)
    
    # Check if user is a student
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'student':
        messages.error(request, "Only students can add properties to watchlist.")
        return redirect('properties:detail', pk=property_id)
    
    # Check if already in watchlist
    if Watchlist.objects.filter(student=request.user.profile, property=property_obj).exists():
        messages.info(request, "This property is already in your watchlist.")
    else:
        Watchlist.objects.create(student=request.user.profile, property=property_obj)
        messages.success(request, f"Added {property_obj.title} to your watchlist.")
    
    return redirect('properties:detail', pk=property_id)


@login_required
def remove_from_watchlist(request, property_id):
    property_obj = get_object_or_404(Property, id=property_id)
    
    watchlist_item = get_object_or_404(Watchlist, student=request.user.profile, property=property_obj)
    watchlist_item.delete()
    
    messages.success(request, f"Removed {property_obj.title} from your watchlist.")
    return redirect('properties:detail', pk=property_id)


@login_required
def view_watchlist(request):
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'student':
        messages.error(request, "Only students can view watchlist.")
        return redirect('dashboard:home')
    
    watchlist_items = Watchlist.objects.filter(student=request.user.profile).select_related('property')
    
    # Check availability for each watched property
    for item in watchlist_items:
        item.property.has_available_rooms = item.property.rooms.filter(is_available=True).exists()
    
    return render(request, 'properties/watchlist.html', {
        'watchlist_items': watchlist_items
    })

@login_required
@user_passes_test(lambda u: u.is_staff)
def debug_notifications(request):
    """Staff-only diagnostic view of the notification system.

    Previously this only required login, which meant any student or
    landlord could view every other user's watchlist and notification
    history. It's now restricted to staff accounts and no longer prints
    user data to the server console.
    """
    from properties.models import Notification, Watchlist
    from accounts.models import Profile

    students = Profile.objects.filter(role='student').select_related('user')
    watchlists = Watchlist.objects.select_related('student__user', 'property')
    notifications = Notification.objects.select_related('user__user').order_by('-created_at')[:100]

    context = {
        'students': students,
        'watchlists': watchlists,
        'notifications': notifications,
    }
    return render(request, 'properties/debug_notifications.html', context)
