from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def tr(context, pidgin, english, *args):
    lang = context.get('lang', 'english')
    s = pidgin if lang == 'pidgin' else english
    if args:
        try:
            return s.format(*args)
        except (IndexError, KeyError, ValueError):
            return s
    return s
