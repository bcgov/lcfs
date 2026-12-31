"""
Jinja templates for generated documents.

Templates render in a sandbox with autoescaping and StrictUndefined: merge
data can't inject markup, templates can't reach Python internals (which
matters once the business edits wording in the portal), and a missing field
fails loudly instead of leaving a blank in an issued record.
"""

import hashlib
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Protocol

from jinja2 import BaseLoader, FileSystemLoader, StrictUndefined, Template, meta
from jinja2.sandbox import SandboxedEnvironment

from lcfs.utils.dates import PACIFIC_TZ

TEMPLATES_DIR = Path(__file__).parent / "templates"


def _as_datetime_or_date(value: Any) -> Optional[date]:
    """Accept dates, datetimes and their ISO strings (the stored context form)."""
    if value is None or value == "":
        return None
    if isinstance(value, (date, datetime)):
        return value
    if isinstance(value, str):
        try:
            return (
                datetime.fromisoformat(value)
                if "T" in value
                else date.fromisoformat(value)
            )
        except ValueError:
            pass
    raise ValueError(f"Not a date: {value!r}")


def _in_pacific(value: date) -> date:
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(PACIFIC_TZ)
    return value


def format_date(value: Any) -> str:
    """``November 27, 2026``, as the Pacific calendar date for aware datetimes."""
    parsed = _as_datetime_or_date(value)
    if parsed is None:
        return ""
    parsed = _in_pacific(parsed)
    return f"{parsed:%B} {parsed.day}, {parsed.year}"


def format_datetime(value: Any) -> str:
    """``November 27, 2026, 2:05 PM PST`` in Pacific time."""
    parsed = _as_datetime_or_date(value)
    if parsed is None:
        return ""
    if not isinstance(parsed, datetime):
        return format_date(parsed)
    parsed = _in_pacific(parsed)
    hour = parsed.hour % 12 or 12
    zone = f" {parsed.tzname()}" if parsed.tzinfo is not None else ""
    return (
        f"{parsed:%B} {parsed.day}, {parsed.year}, "
        f"{hour}:{parsed:%M} {'AM' if parsed.hour < 12 else 'PM'}{zone}"
    )


def _as_decimal(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"Not a number: {value!r}") from None


def format_number(value: Any, decimals: int = 2, signed: bool = False) -> str:
    """
    ``1,234.50``; accepts numbers and numeric strings (Decimals are stored as
    strings). ``signed`` adds a leading ``+`` to positive values, for changes.
    """
    if value is None or value == "":
        return ""
    number = _as_decimal(value)
    sign = "+" if signed and number > 0 else ""
    return f"{sign}{number:,.{decimals}f}"


def format_currency(value: Any) -> str:
    """``$1,234.50`` and ``-$1,234.50`` (Canadian dollars)."""
    if value is None or value == "":
        return ""
    number = _as_decimal(value)
    return f"{'-' if number < 0 else ''}${abs(number):,.2f}"


def build_environment(loader: BaseLoader) -> SandboxedEnvironment:
    env = SandboxedEnvironment(
        loader=loader,
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["date"] = format_date
    env.filters["datetime"] = format_datetime
    env.filters["number"] = format_number
    env.filters["currency"] = format_currency
    return env


class TemplateStore(Protocol):
    """Where templates come from. Files today; a database store can follow."""

    def get_template(self, name: str) -> Template: ...

    def version(self, name: str) -> str: ...


class FileTemplateStore:
    """Templates kept in the repository, versioned by a hash of their sources."""

    def __init__(self, *roots: Path) -> None:
        self.env = build_environment(
            FileSystemLoader([str(root) for root in (roots or (TEMPLATES_DIR,))])
        )

    def get_template(self, name: str) -> Template:
        return self.env.get_template(name)

    def render(self, name: str, context: Mapping[str, Any]) -> str:
        return self.get_template(name).render(**context)

    def version(self, name: str) -> str:
        """
        SHA-256 of the template and every template it statically includes,
        imports or extends, so a change to a shared partial changes the
        version of every document that uses it.
        """
        digest = hashlib.sha256()
        for template_name in sorted(self._referenced(name)):
            source, _, _ = self.env.loader.get_source(self.env, template_name)
            digest.update(template_name.encode())
            digest.update(b"\0")
            digest.update(source.encode())
            digest.update(b"\0")
        return digest.hexdigest()

    def _referenced(self, name: str, seen: Optional[set[str]] = None) -> set[str]:
        seen = set() if seen is None else seen
        if name in seen:
            return seen
        seen.add(name)
        source, _, _ = self.env.loader.get_source(self.env, name)
        children: Iterable[Optional[str]] = meta.find_referenced_templates(
            self.env.parse(source)
        )
        for child in children:
            if child is None:
                raise ValueError(
                    f"Template '{name}' references a template by a dynamic name; "
                    "use a literal name so its version can be tracked."
                )
            self._referenced(child, seen)
        return seen
