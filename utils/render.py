from jinja2 import Template

def render_template(template_str: str, **kwargs) -> str:
    return Template(template_str).render(**kwargs)
