"""Workspace chrome for the circStudio app: menu bar, tool rail and status bar.

The analysis tabs keep their own ``*_ui`` / ``*_server`` modules. This file
only builds what surrounds them, so that the app reads like a desktop editing
tool:

* a menu bar (File, View, Analysis, Help) along the top,
* a narrow tool rail on the left with one icon per panel,
* a status bar along the bottom saying what is loaded.

Every control that switches panels sends the panel's title to
``input.cs_nav``; menu commands handled by the server go to ``input.cs_menu``.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import metadata

import plotly.graph_objects as go
import plotly.io as pio
from htmltools import HTML, Tag, TagList, tags
from shiny import ui

# ---------------------------------------------------------------------------
# Panels
# ---------------------------------------------------------------------------
# Titles are also the values the assistant's ``nav:`` links point at, so they
# must not change without updating modules/llm_chat.py.


@dataclass(frozen=True)
class Panel:
    title: str
    module_id: str
    group: str  # "data", "analysis", "models" or "assistant"
    icon: str  # SVG path data on a 24 x 24 grid, drawn with a stroke


PANELS: tuple[Panel, ...] = (
    Panel("Data Upload", "upload", "data",
          '<path d="M12 15V4M7.5 8.5 12 4l4.5 4.5"/><path d="M4 14v5h16v-5"/>'),
    Panel("Preprocessing", "preprocess", "data",
          '<path d="M4 7h9M17 7h3M4 12h3M11 12h9M4 17h11M19 17h1"/>'
          '<circle cx="15" cy="7" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="17" r="2"/>'),
    Panel("Batch Overview", "batch", "data",
          '<rect x="4" y="4" width="7" height="7" rx="1"/><rect x="13" y="4" width="7" height="7" rx="1"/>'
          '<rect x="4" y="13" width="7" height="7" rx="1"/><rect x="13" y="13" width="7" height="7" rx="1"/>'),
    Panel("Daily Profile", "daily", "analysis",
          '<circle cx="12" cy="12" r="8"/><path d="M12 7v5l3.5 2"/>'),
    Panel("Sleep Scoring", "sleep", "analysis",
          '<path d="M19.5 14.5A7.5 7.5 0 1 1 9.5 4.5a6 6 0 0 0 10 10Z"/>'),
    Panel("Cosinor", "cosinor", "analysis",
          '<path d="M3 12c2.25-6 4.5-6 6.75 0s4.5 6 6.75 0 3-4 4.5-4"/>'),
    Panel("LIDS", "lids", "analysis",
          '<path d="M3 12c1.5-7 3-7 4.5 0s2.5 5 4 0 2-3 3 0 1.5 2 2.5 0 1.5-1 4 0"/>'),
    Panel("Fractal / MFDFA", "fractal", "analysis",
          '<path d="M12 4 20.5 19h-17Z"/><path d="M7.75 11.5h8.5L12 19Z"/>'),
    Panel("FLM", "flm", "analysis",
          '<path d="M4 4v16h16"/><path d="M7 16c2.5 0 3.5-9 6-9s3.5 6 6 6"/>'),
    Panel("SSA", "ssa", "analysis",
          '<path d="M3 7c3-3 6 3 9 0s6 3 9 0"/><path d="M3 12c3-2 6 2 9 0s6 2 9 0"/><path d="M3 17h18"/>'),
    Panel("Circadian Models", "circ", "models",
          '<ellipse cx="12" cy="12" rx="9" ry="5"/><circle cx="19.2" cy="9.4" r="1.6" fill="currentColor"/>'),
    Panel("Assistant", "chat", "assistant",
          '<path d="M5 5h14a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-8l-4 3v-3H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Z"/>'),
)


def _icon(path_data: str, size: int = 20) -> HTML:
    return HTML(
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{path_data}</svg>'
    )


# ---------------------------------------------------------------------------
# Menu bar
# ---------------------------------------------------------------------------
_LOGO = HTML(
    '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">'
    '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2.4" opacity=".35"/>'
    '<path d="M12 3a9 9 0 0 1 9 9" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>'
    '<circle cx="12" cy="12" r="2.6" fill="currentColor"/></svg>'
)

_REPO = "https://github.com/djmarques/circStudio"


def _item(label: str, **attrs) -> Tag:
    """One menu entry. ``nav`` switches panel, ``action`` runs a command."""
    data = {}
    if "nav" in attrs:
        data["data-nav"] = attrs.pop("nav")
    if "action" in attrs:
        data["data-action"] = attrs.pop("action")
    if "href" in attrs:
        return tags.a(label, href=attrs.pop("href"), target="_blank", rel="noopener",
                      role="menuitem", class_="cs-menu-item", tabindex="-1")
    return tags.button(label, type="button", role="menuitem", class_="cs-menu-item",
                       tabindex="-1", **data)


def _sep() -> Tag:
    return tags.div(class_="cs-menu-sep", role="separator")


def _menu(label: str, *items: Tag) -> Tag:
    return tags.div(
        tags.button(label, type="button", class_="cs-menu-title",
                    aria_haspopup="menu", aria_expanded="false"),
        tags.div(*items, class_="cs-menu-list", role="menu", aria_label=label),
        class_="cs-menu",
    )


def menu_bar() -> Tag:
    by_group = lambda g: [_item(p.title, nav=p.title) for p in PANELS if p.group == g]  # noqa: E731
    return tags.header(
        tags.div(_LOGO, tags.span("circStudio"), class_="cs-brand"),
        tags.nav(
            _menu(
                "File",
                _item("Open recording…", action="open-file"),
                _item("Open folder of recordings…", action="open-folder"),
                _sep(),
                _item("Preprocess recording", nav="Preprocessing"),
                _item("Compare recordings", nav="Batch Overview"),
            ),
            _menu(
                "View",
                _item("Show or hide side panel", action="toggle-panel"),
                _item("Full screen", action="fullscreen"),
                _sep(),
                *by_group("data"),
                _sep(),
                _item("Assistant", nav="Assistant"),
            ),
            _menu(
                "Analysis",
                *by_group("analysis"),
                _sep(),
                *by_group("models"),
            ),
            _menu(
                "Help",
                _item("Documentation and tutorials", href=_REPO + "#readme"),
                _item("Report a problem", href=_REPO + "/issues"),
                _sep(),
                _item("About circStudio", action="about"),
            ),
            class_="cs-menus",
            aria_label="Main menu",
        ),
        class_="cs-menubar",
    )


# ---------------------------------------------------------------------------
# Tool rail
# ---------------------------------------------------------------------------
def tool_rail() -> Tag:
    children: list[Tag] = []
    previous_group = None
    for p in PANELS:
        if previous_group is not None and p.group != previous_group:
            children.append(tags.div(class_="cs-rail-sep", role="separator"))
        previous_group = p.group
        children.append(
            tags.button(
                _icon(p.icon),
                type="button",
                class_="cs-rail-btn" + (" is-active" if p is PANELS[0] else ""),
                aria_label=p.title,
                data_value=p.title,
                data_tip=p.title,
            )
        )
    return tags.aside(*children, class_="cs-rail", aria_label="Panels")


# ---------------------------------------------------------------------------
# Status bar
# ---------------------------------------------------------------------------
def _version() -> str:
    try:
        return metadata.version("circstudio")
    except metadata.PackageNotFoundError:
        return ""


_VERSION = _version()


def _epoch_text(raw) -> str | None:
    """Epoch length in plain units, e.g. "60 s" or "1 min"."""
    import pandas as pd

    try:
        seconds = pd.Timedelta(raw.frequency).total_seconds()
    except Exception:
        return None
    if seconds >= 60 and seconds % 60 == 0:
        return f"{seconds / 60:g} min"
    return f"{seconds:g} s"


def _span_text(raw) -> str | None:
    try:
        idx = raw.activity.index
        return f"{idx[0]:%d %b %Y} to {idx[-1]:%d %b %Y}"
    except Exception:
        return None


def status_cells(mode, single, batch, subject, panel) -> TagList:
    """Cells shown in the status bar, left to right."""
    from utils import active_raw  # app/utils.py

    cells: list[Tag] = []
    loaded = (single is not None) if mode == "single" else (batch is not None and len(batch) > 0)

    state = "is-ready" if loaded else "is-idle"
    if not loaded:
        text = "No recording open"
    elif mode == "single":
        text = "One recording"
    else:
        text = f"{len(batch)} recordings"
    cells.append(tags.span(tags.i(class_=f"cs-state {state}"), text, class_="cs-cell"))

    if loaded:
        if mode == "batch" and subject:
            cells.append(tags.span(f"Subject {subject}", class_="cs-cell"))
        try:
            raw = active_raw(lambda: mode, lambda: single, lambda: batch, subject)
        except Exception:
            raw = None
        if raw is not None:
            epoch = _epoch_text(raw)
            if epoch:
                cells.append(tags.span(f"{epoch} epochs", class_="cs-cell"))
            span = _span_text(raw)
            if span:
                cells.append(tags.span(span, class_="cs-cell"))

    cells.append(tags.span(class_="cs-spacer"))
    if panel:
        cells.append(tags.span(panel, class_="cs-cell"))
    if _VERSION:
        cells.append(tags.span(f"circStudio {_VERSION}", class_="cs-cell"))
    return TagList(*cells)


# ---------------------------------------------------------------------------
# Plotly theme matching the workspace
# ---------------------------------------------------------------------------
def install_plotly_theme() -> None:
    """Make every Plotly figure in the app use the dark workspace colours."""
    base = pio.templates["plotly_dark"]
    template = go.layout.Template(base)
    axis = dict(
        gridcolor="#34363c",
        zerolinecolor="#45474e",
        linecolor="#45474e",
        tickcolor="#45474e",
    )
    template.layout.update(
        paper_bgcolor="#202125",
        plot_bgcolor="#202125",
        font=dict(family="IBM Plex Sans, Helvetica Neue, Arial, sans-serif",
                  color="#c9cbd1", size=12),
        colorway=["#5b9cf5", "#e8a33d", "#56c2a6", "#e2677a", "#a98bf0",
                  "#d6d36a", "#6cc6e8", "#f08f5b"],
        xaxis=axis,
        yaxis=axis,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#2c2e33", bordercolor="#45474e",
                        font=dict(color="#e4e5e8")),
    )
    pio.templates["circstudio"] = template
    pio.templates.default = "circstudio"


# ---------------------------------------------------------------------------
# Head: fonts, stylesheet and the small script that drives the chrome
# ---------------------------------------------------------------------------
_SCRIPT = """
(function () {
  document.documentElement.setAttribute('data-bs-theme', 'dark');

  function go(title) {
    if (!title || !window.Shiny || !Shiny.setInputValue) return;
    markActive(title);
    Shiny.setInputValue('cs_nav', title, {priority: 'event'});
  }
  function markActive(title) {
    document.querySelectorAll('.cs-rail-btn').forEach(function (b) {
      var on = b.getAttribute('data-value') === title;
      b.classList.toggle('is-active', on);
      if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    });
  }

  // Name each panel at the top of its side panel, like a tool palette.
  function labelPanels() {
    document.querySelectorAll('.cs-stage .tab-content > .tab-pane').forEach(function (pane) {
      var side = pane.querySelector('.bslib-sidebar-layout > .sidebar');
      if (!side || side.querySelector('.cs-panel-head')) return;
      var head = document.createElement('div');
      head.className = 'cs-panel-head';
      head.textContent = pane.getAttribute('data-value');
      side.insertBefore(head, side.firstChild);
    });
  }

  // ---- Menus -------------------------------------------------------------
  var openMenu = null;
  function closeMenus() {
    if (!openMenu) return;
    openMenu.classList.remove('is-open');
    openMenu.querySelector('.cs-menu-title').setAttribute('aria-expanded', 'false');
    openMenu = null;
  }
  function open(menu, focusFirst) {
    if (openMenu && openMenu !== menu) closeMenus();
    openMenu = menu;
    menu.classList.add('is-open');
    menu.querySelector('.cs-menu-title').setAttribute('aria-expanded', 'true');
    if (focusFirst) {
      var first = menu.querySelector('.cs-menu-item');
      if (first) first.focus();
    }
  }
  function run(item) {
    closeMenus();
    var nav = item.getAttribute('data-nav');
    var action = item.getAttribute('data-action');
    if (nav) return go(nav);
    if (action === 'open-file' || action === 'open-folder') {
      // Show Data Upload with the matching loading mode already picked
      go('Data Upload');
      var mode = action === 'open-file' ? 'single' : 'batch';
      var radio = document.querySelector('input[name="upload-load_mode"][value="' + mode + '"]');
      if (radio && !radio.checked) radio.click();
      return;
    }
    if (action === 'toggle-panel') {
      var t = document.querySelector('.cs-stage .tab-pane.active .bslib-sidebar-layout > .collapse-toggle');
      if (t) t.click();
    } else if (action === 'fullscreen') {
      if (document.fullscreenElement) document.exitFullscreen();
      else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
    } else if (action) {
      Shiny.setInputValue('cs_menu', action, {priority: 'event'});
    }
  }

  document.addEventListener('click', function (e) {
    var rail = e.target.closest('.cs-rail-btn');
    if (rail) return go(rail.getAttribute('data-value'));

    var title = e.target.closest('.cs-menu-title');
    if (title) {
      var menu = title.parentElement;
      if (openMenu === menu) closeMenus(); else open(menu, false);
      return;
    }
    var item = e.target.closest('.cs-menu-item');
    if (item) { if (item.tagName === 'BUTTON') run(item); else closeMenus(); return; }
    if (!e.target.closest('.cs-menu')) closeMenus();
  });

  // While one menu is open, pointing at another title opens that one instead.
  document.addEventListener('mouseover', function (e) {
    var title = e.target.closest('.cs-menu-title');
    if (openMenu && title && title.parentElement !== openMenu) open(title.parentElement, false);
  });

  document.addEventListener('keydown', function (e) {
    if (!openMenu) {
      var t = e.target.closest && e.target.closest('.cs-menu-title');
      if (t && (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ')) {
        e.preventDefault(); open(t.parentElement, true);
      }
      return;
    }
    var items = Array.prototype.slice.call(openMenu.querySelectorAll('.cs-menu-item'));
    var i = items.indexOf(document.activeElement);
    var menus = Array.prototype.slice.call(document.querySelectorAll('.cs-menu'));
    var m = menus.indexOf(openMenu);
    if (e.key === 'Escape') {
      var ttl = openMenu.querySelector('.cs-menu-title'); closeMenus(); ttl.focus();
    } else if (e.key === 'ArrowDown') {
      e.preventDefault(); items[(i + 1) % items.length].focus();
    } else if (e.key === 'ArrowUp') {
      e.preventDefault(); items[(i - 1 + items.length) % items.length].focus();
    } else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      e.preventDefault();
      var next = menus[(m + (e.key === 'ArrowRight' ? 1 : -1) + menus.length) % menus.length];
      open(next, true);
    } else if (e.key === 'Tab') {
      closeMenus();
    }
  });

  document.addEventListener('DOMContentLoaded', labelPanels);
  document.addEventListener('shiny:connected', function () {
    labelPanels();
    Shiny.addCustomMessageHandler('cs-active', markActive);
  });
})();
"""

THEME_HEAD = TagList(
    ui.head_content(
        tags.link(rel="preconnect", href="https://fonts.googleapis.com"),
        tags.link(rel="preconnect", href="https://fonts.gstatic.com", crossorigin=""),
        tags.link(
            rel="stylesheet",
            href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500"
                 "&family=IBM+Plex+Sans:wght@400;500;600&display=swap",
        ),
        tags.link(rel="stylesheet", href="theme.css"),
        tags.script(HTML(_SCRIPT)),
    )
)
