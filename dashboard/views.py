from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from accounts.models import Profile
from properties.models import Property, Room, RentalPeriod

@login_required
def home(request):
    profile = get_object_or_404(Profile, user=request.user)
    
    if profile.role == 'landlord':
        # ... your existing landlord code ...
        properties = Property.objects.filter(landlord=profile).prefetch_related(
            'rooms', 
            'rooms__tenants'
        ).order_by('-created_at')
        
        for prop in properties:
            prop.total_rooms = prop.rooms.count()
            prop.available_rooms = prop.rooms.filter(is_available=True).count()
            prop.total_tenants = sum(room.tenants.count() for room in prop.rooms.all())
        
        return render(
            request,
            'dashboard/landlord_home.html',
            {'profile': profile, 'properties': properties}
        )
    else:
        # STUDENT DASHBOARD WITH RENTAL HISTORY TABLE
        # Get ALL rooms where student is currently assigned
        current_rooms = Room.objects.filter(tenants=profile)
        
        # Get rental history (last 5 stays for the table)
        rental_history = RentalPeriod.objects.filter(
            student=profile
        ).select_related('room', 'room__property').order_by('-start_date')[:5]
        
        # Calculate statistics for the dashboard
        total_stays = RentalPeriod.objects.filter(student=profile).count()
        completed_stays = RentalPeriod.objects.filter(
            student=profile, 
            is_active=False
        ).count()
        active_stays = RentalPeriod.objects.filter(
            student=profile, 
            is_active=True
        ).count()
        
        # Calculate total rent paid
        total_rent_result = RentalPeriod.objects.filter(
            student=profile
        ).aggregate(total=Sum('total_amount'))
        total_rent_paid = total_rent_result['total'] or 0
        
        
        return render(
            request,
            'dashboard/student_home.html',
            {
                'profile': profile,
                'current_rooms': current_rooms,
                'rental_history': rental_history,
                'total_stays': total_stays,
                'completed_stays': completed_stays,
                'active_stays': active_stays,
                'total_rent_paid': total_rent_paid,
            }
        )