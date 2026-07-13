from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Q
from .models import Message, Conversation, Property, Room, Profile


@login_required
def inbox(request):
    profile = request.user.profile

    conversations = Conversation.objects.filter(
        Q(participant1=profile) | Q(participant2=profile)
    ).select_related(
        'participant1', 'participant2', 'related_property', 'room', 'last_message'
    ).distinct().order_by('-updated_at')

    # Add computed fields
    for conv in conversations:
        conv.other_user = conv.get_other_participant(profile)
        conv.unread_count = conv.get_unread_count(profile)

    return render(request, 'properties/messaging/inbox.html', {
        'conversations': conversations,
        'active_tab': 'inbox',
    })



@login_required
def conversation_detail(request, conversation_id):
    """View a specific conversation"""
    profile = request.user.profile

    conversation = get_object_or_404(
        Conversation.objects.filter(
            Q(participant1=profile) | Q(participant2=profile)
        ),
        id=conversation_id,
    )

    # Mark unread messages as read
    other_participant = conversation.get_other_participant(profile)

    Message.objects.filter(
        sender=other_participant,
        recipient=profile,
        related_property=conversation.related_property,  # FIXED
        room=conversation.room,
        is_read=False,
    ).update(is_read=True)

    # Load all messages in the conversation
    conversation_messages = conversation.get_messages()

    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        if content:
            message = conversation.add_message(profile, content)
            messages.success(request, "Message sent successfully!")
            return redirect('properties:conversation_detail', conversation_id=conversation.id)

    context = {
        'conversation': conversation,
        'other_user': other_participant,
        'messages': conversation_messages,
        'active_tab': 'inbox',
    }
    return render(request, 'properties/messaging/conversation.html', context)


@login_required
def start_conversation(request):
    """Start a new conversation"""
    profile = request.user.profile

    if request.method == 'POST':
        property_id = request.POST.get('property_id')
        room_id = request.POST.get('room_id')
        landlord_id = request.POST.get('landlord_id')
        message_content = request.POST.get('message', '').strip()
        subject = request.POST.get('subject', '')

        if not message_content:
            messages.error(request, "Message cannot be empty.")
            return redirect(request.META.get('HTTP_REFERER', 'properties:list'))

        try:
            property_obj = Property.objects.get(id=property_id) if property_id else None
            room_obj = Room.objects.get(id=room_id) if room_id else None
            landlord = Profile.objects.get(id=landlord_id, role='landlord') if landlord_id else None

            if not landlord:
                messages.error(request, "Landlord not found.")
                return redirect(request.META.get('HTTP_REFERER', 'properties:list'))

            # Check if conversation already exists
            conversation = Conversation.objects.filter(
                Q(participant1=profile, participant2=landlord)
                | Q(participant1=landlord, participant2=profile),
                related_property=property_obj,  # FIXED
                room=room_obj,
            ).first()

            # Create new conversation if not found
            if not conversation:
                conversation = Conversation.objects.create(
                    participant1=profile,
                    participant2=landlord,
                    related_property=property_obj,  # FIXED
                    room=room_obj,
                )

            # Add the initial message
            conversation.add_message(profile, message_content, subject)

            messages.success(
                request,
                "Message sent successfully! You can continue the conversation in your inbox.",
            )
            return redirect('properties:conversation_detail', conversation_id=conversation.id)

        except (Property.DoesNotExist, Room.DoesNotExist, Profile.DoesNotExist):
            messages.error(request, "Invalid property, room, or landlord.")
            return redirect(request.META.get('HTTP_REFERER', 'properties:list'))

    return redirect('properties:list')


@login_required
def send_message_ajax(request):
    """AJAX endpoint for sending messages"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        profile = request.user.profile
        conversation_id = request.POST.get('conversation_id')
        message_content = request.POST.get('message', '').strip()

        if not message_content:
            return JsonResponse({'error': 'Message cannot be empty'}, status=400)

        conversation = get_object_or_404(
            Conversation.objects.filter(
                Q(participant1=profile) | Q(participant2=profile)
            ),
            id=conversation_id,
        )

        message = conversation.add_message(profile, message_content)

        return JsonResponse({
            'success': True,
            'message_id': message.id,
            'content': message.content,
            'created_at': message.created_at.strftime('%b %d, %Y %I:%M %p'),
            'sender_name': profile.user.get_full_name() or profile.user.username,
        })

    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def get_unread_count(request):
    """Get unread message count for current user"""
    profile = request.user.profile

    unread_count = Message.objects.filter(
        recipient=profile,
        is_read=False,
    ).count()

    return JsonResponse({'unread_count': unread_count})


def get_unread_message_count(profile):
    """Helper function to get unread message count"""
    return Message.objects.filter(
        recipient=profile,
        is_read=False,
    ).count()
