import yaml, os
from jinja2 import Template

def load_prompt(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def render_prompt(template_str: str, **kwargs) -> str:
    tmpl = Template(template_str)
    return tmpl.render(**kwargs)
