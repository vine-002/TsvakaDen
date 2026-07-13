from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Property, Room, Notification, BookingRequest


@login_required
def request_booking(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    property_obj = room.property
    student_profile = request.user.profile

    if student_profile.role != 'student':
        messages.error(request, "Only students can request bookings.")
        return redirect('properties:detail', pk=property_obj.id)

    existing = BookingRequest.objects.filter(student=student_profile, room=room, status='pending').exists()
    if existing:
        messages.warning(request, "You already have a pending booking request for this room.")
        return redirect('properties:detail', pk=property_obj.id)

    if request.method == 'POST':
        rental_type = request.POST.get('rental_type', 'short_term')
        move_in_date = request.POST.get('move_in_date')
        move_out_date = request.POST.get('move_out_date') or None
        message = request.POST.get('message', '')

        if not move_in_date:
            messages.error(request, "Please provide a move-in date.")
            return redirect('properties:detail', pk=property_obj.id)

        BookingRequest.objects.create(
            student=student_profile,
            room=room,
            rental_type=rental_type,
            move_in_date=move_in_date,
            move_out_date=move_out_date,
            message=message,
            status='pending'
        )

        Notification.objects.create(
            user=property_obj.landlord,
            notification_type='general',
            title='New Booking Request',
            message=f'{student_profile.user.get_full_name() or student_profile.user.username} has requested to book {room.name} at {property_obj.title}.',
            property=property_obj,
            room=room,
        )

        messages.success(request, "Booking request sent! The landlord will respond soon.")
        return redirect('properties:my_booking_requests')

    # GET - show booking form modal is handled in the template
    return redirect('properties:detail', pk=property_obj.id)


@login_required
def my_booking_requests(request):
    student_profile = request.user.profile
    booking_requests = BookingRequest.objects.filter(student=student_profile).order_by('-created_at')
    return render(request, 'properties/my_booking_requests.html', {'booking_requests': booking_requests})


@login_required
def cancel_booking_request(request, booking_id):
    booking = get_object_or_404(BookingRequest, id=booking_id, student=request.user.profile)
    if booking.status == 'pending':
        booking.status = 'cancelled'
        booking.save()
        messages.success(request, "Booking request cancelled.")
    else:
        messages.error(request, "This request can no longer be cancelled.")
    return redirect('properties:my_booking_requests')


@login_required
def landlord_booking_requests(request):
    landlord_profile = request.user.profile
    pending = BookingRequest.objects.filter(room__property__landlord=landlord_profile, status='pending')
    handled = BookingRequest.objects.filter(room__property__landlord=landlord_profile).exclude(status='pending')
    return render(request, 'properties/landlord_booking_requests.html', {
        'pending_requests': pending,
        'handled_requests': handled,
    })


@login_required
def handle_booking_request(request, booking_id):
    booking = get_object_or_404(BookingRequest, id=booking_id, room__property__landlord=request.user.profile)

    if request.method == 'POST':
        action = request.POST.get('action')
        landlord_note = request.POST.get('landlord_note', '')

        if action == 'approve':
            booking.status = 'approved'
            booking.landlord_note = landlord_note
            booking.save()
            Notification.objects.create(
                user=booking.student,
                notification_type='assigned',
                title='Booking Request Approved!',
                message=f'Your booking request for {booking.room.name} at {booking.room.property.title} has been approved!',
                property=booking.room.property,
                room=booking.room,
            )
            messages.success(request, "Booking approved.")

        elif action == 'reject':
            booking.status = 'rejected'
            booking.landlord_note = landlord_note
            booking.save()
            Notification.objects.create(
                user=booking.student,
                notification_type='general',
                title='Booking Request Update',
                message=f'Your booking request for {booking.room.name} at {booking.room.property.title} was not approved.',
                property=booking.room.property,
                room=booking.room,
            )
            messages.info(request, "Booking request rejected.")

    return redirect('properties:landlord_booking_requests')
