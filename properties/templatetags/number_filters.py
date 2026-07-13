from django import template
import math

register = template.Library()

@register.filter
def sigfig(value, figures=3):
    """Format number to specified significant figures"""
    try:
        value = float(value)
        if value == 0:
            return "0"
        
        # Calculate the order of magnitude
        order = math.floor(math.log10(abs(value)))
        
        # Calculate decimal places needed
        decimal_places = figures - 1 - order
        decimal_places = max(0, decimal_places)
        
        # Format the number
        formatted = f"{value:.{decimal_places}f}"
        
        # Remove trailing .0 if present
        if '.' in formatted:
            formatted = formatted.rstrip('0').rstrip('.') if '.' in formatted else formatted
        
        return formatted
    except (ValueError, TypeError, AttributeError):
        return value