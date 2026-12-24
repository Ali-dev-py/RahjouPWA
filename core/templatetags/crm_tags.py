from django import template
from ..visitor_assignment import is_visitor

register = template.Library()


@register.simple_tag(takes_context=True)
def crm_can_edit_prospect(context, customer):
    request = context.get('request')
    user = getattr(request, 'plus_user', None) if request else None
    return bool(user and customer and customer.custtypecode == 1 and not is_visitor(user))
