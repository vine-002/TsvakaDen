from django import template

register = template.Library()

@register.filter
def unread_count(notifications):
    """Count unread notifications"""
    return notifications.filter(is_read=False).count()

@register.filter
def unread_notifications(notifications):
    """Filter only unread notifications"""
    return notifications.filter(is_read=False)

@register.filter
def notification_icon(notification_type):
    """Get appropriate icon for notification type"""
    icons = {
        'assigned': 'bi-check-circle-fill text-success',
        'unassigned': 'bi-x-circle-fill text-warning',
        'room_available': 'bi-house-door-fill text-info',
        'roommate_joined': 'bi-person-plus-fill text-success',
        'roommate_left': 'bi-person-dash-fill text-warning',
        'rent_reminder': 'bi-currency-dollar text-danger',  # ADD THIS
        'new_property': 'bi-plus-circle-fill text-primary',
        'price_drop': 'bi-arrow-down-circle-fill text-success',
        'general': 'bi-info-circle-fill text-secondary',
    }
    return icons.get(notification_type, 'bi-info-circle-fill text-secondary')

