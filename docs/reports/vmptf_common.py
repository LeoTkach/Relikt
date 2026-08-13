"""Спільні хелпери для звітів ВМПтФ (Relikt / DataPulse / UrbanChronicle)."""

from pathlib import Path

from zvit import TitlePageConfig, ZvitBuilder, add_title_page


def h(builder: ZvitBuilder, text: str, *, page_break: bool = False) -> None:
    para = builder.add_paragraph(
        text,
        kind="title_left",
        page_break_before=page_break,
        keep_with_next=True,
    )
    para.paragraph_format.first_line_indent = builder.style.first_line_indent


def p(builder: ZvitBuilder, text: str) -> None:
    builder.add_paragraph(text)


def section_gap(builder: ZvitBuilder) -> None:
    builder.add_blank(1)


def after_figure(builder: ZvitBuilder) -> None:
    builder.add_blank(1)


def add_figure_if_exists(
    builder: ZvitBuilder,
    path: Path,
    caption: str,
) -> bool:
    """Додає рисунок лише якщо файл існує. Повертає True, якщо додано."""
    if not path.exists():
        print(f"skip figure (missing): {path}")
        return False
    builder.add_figure(path, caption)
    after_figure(builder)
    return True


def add_vmptf_title_page(builder: ZvitBuilder, config: TitlePageConfig) -> None:
    add_title_page(builder, config)


def code(builder: ZvitBuilder, text: str) -> None:
    builder.add_code(text)
