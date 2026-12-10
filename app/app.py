"""
circStudio Shiny web app
-------------------------
Each analysis tab is a Shiny module in its own file in the modules package. This file 
assembles them into a single Shiny app and defines the per-session reactive state passed
to every module.

Each analysis page has two parts:
    1. A ``*_ui``function, which defines what the user sees in the browser.
    2. A ``*_server``function, which defines what happens when the user uploads data, clicks
    buttons, changes parameters, or requests plots.

Launch with::

    cd /path/to/circStudio
    pip install -e src/
    pip install -r app/requirements.txt
    shiny run app/app.py

The three top-level reactive values (``rv_single``, ``rv_batch``, ``rv_mode``)
plus a shared ``rv_active_subject`` are created per session and threaded into
each module so the analysis tabs always operate on the active recording.

Data flow
----------
The app keeps four shared reactive (rv) values per user session:

``rv_single``
    Holds one uploaded actigraphy file, i.e., a ``Raw``object.

``rv_batch``
    Holds a batch collection when several a directory with several recordings
    is specified.

``rv_mode``
    Either "single" or "batch", depending on whether the user uploaded a single
    recording or specified a directory with several recordings.

``rv_active_subject```
    In batch mode, stores which subject is currently selected for analysis.

These values are passed into the modlules so that all tabsanalyse the same currently
active recording or subject.
"""
# ---------------------------------------------------------------------------
# Project directory structure
# ---------------------------------------------------------------------------
# circStudio/
# ├── app/
# │   ├── app.py
# │   ├── modules/
# │   └── www/
# └── src/
#     └── circstudio/
#
# The code below constructs this structure from the location of app.py
# ---------------------------------------------------------------------------

from pathlib import Path
from import_paths import _add_import_path

# Absolute path to this app.py file (Path(__file__) == path to this file)
_this_file = Path(__file__).resolve()

# Directory containing this app.py file (app/)
app_dir = _this_file.parent

# Project (circStudio/) directory
_project_dir = app_dir.parent

# Source code directory containing the circStudio package
src_dir = _project_dir / "src"

# Put app/ and src/ on the import path so `modules`, `utils`, and `circstudio` resolve
_add_import_path(app_dir)
_add_import_path(src_dir)

# Shiny core imports:
# - App: application object
# - reactive: reactive values/effects/calculations
# - ui: user interface constructors
from shiny import App, reactive, render, ui  # noqa: E402

# Import modules for each analysis tab. Each module has a *_ui and *_server function
from modules.upload import upload_ui, upload_server  # noqa: E402
from modules.preprocessing import preprocessing_ui, preprocessing_server  # noqa: E402
from modules.batch_overview import batch_overview_ui, batch_overview_server # noqa: E402
from modules.daily_profile import daily_profile_ui, daily_profile_server # noqa: E402
from modules.sleep import sleep_ui, sleep_server  # noqa: E402
from modules.cosinor import cosinor_ui, cosinor_server  # noqa: E402
from modules.lids import lids_ui, lids_server  # noqa: E402
from modules.fractal import fractal_ui, fractal_server  # noqa: E402
from modules.flm import flm_ui, flm_server  # noqa: E402
from modules.ssa import ssa_ui, ssa_server  # noqa: E402
from modules.circ_models import circ_models_ui, circ_models_server # noqa : E402
from modules.llm_chat import llm_chat_ui, llm_chat_server  # noqa: E402

# ---------------------------------------------------------------------------
# Workspace layout
# ---------------------------------------------------------------------------
# The app is laid out like a desktop editing tool:
#
#   +-------------------------------------------------------------+
#   | circStudio   File  View  Analysis  Help                     |  menu bar
#   +----+--------------------------------------------------------+
#   |rail| panel (each tab's sidebar) | canvas (each tab's plots) |
#   +----+--------------------------------------------------------+
#   | status bar: what is loaded and which subject is active      |
#   +-------------------------------------------------------------+
#
# The tabs themselves live in a hidden navset; the tool rail, the menus and the
# assistant's navigation links all switch tabs through ``input.cs_nav``.
# The menu bar, rail and status bar markup is built by ``shell.py``.
from shell import (  # noqa: E402
    PANELS,
    THEME_HEAD,
    menu_bar,
    tool_rail,
    install_plotly_theme,
    status_cells,
)

install_plotly_theme()

_MODULE_UI = {
    "upload": upload_ui,
    "preprocess": preprocessing_ui,
    "batch": batch_overview_ui,
    "daily": daily_profile_ui,
    "sleep": sleep_ui,
    "cosinor": cosinor_ui,
    "lids": lids_ui,
    "fractal": fractal_ui,
    "flm": flm_ui,
    "ssa": ssa_ui,
    "circ": circ_models_ui,
    "chat": llm_chat_ui,
}

app_ui = ui.page_fillable(
    THEME_HEAD,
    ui.div(
        menu_bar(),
        tool_rail(),
        ui.div(
            ui.navset_hidden(
                *[
                    ui.nav_panel(p.title, _MODULE_UI[p.module_id](p.module_id), value=p.title)
                    for p in PANELS
                ],
                id="main_nav",
            ),
            class_="cs-stage",
            role="main",
        ),
        ui.div(ui.output_ui("cs_status", inline=False), class_="cs-statusbar"),
        class_="cs-app",
    ),
    padding=0,
    gap=0,
    title="circStudio",
)

def server(input, output, session):
    # -----------------------------------------------------------------------
    # Per-session reactive state
    # -----------------------------------------------------------------------
    # Reactive values are containers that notify downstream code when their
    # contents change. For example, when a user uploads a new recording, tabs
    # that depend on that recording can automatically update

    # Holds a single ``Raw``object
    rv_single = reactive.Value(None)

    # Holds a batch collection of recordings
    rv_batch = reactive.Value(None)

    # Either "single" or "batch"
    rv_mode = reactive.Value("single")

    # Current subject in batch mode
    rv_active_subject = reactive.Value(None)

    # -----------------------------------------------------------------------
    # Connect each tab's server to the shared reactive state. The following
    # four variables constitute the app's shared memory:
    #
    #     rv_single: single loaded actigraphy recording (single mode)
    #     rv_batch: batch collection of recordings (batch mode)
    #     rv_mode: "single" or "batch"
    #     rv_active_subject: current subject in batch mode
    #
    # When one tab updates one, the others will react automatically.
    # -----------------------------------------------------------------------

    # The loading module does not neeed information about the selected subject
    upload_server(
        "upload",
        rv_single,
        rv_batch,
        rv_mode
        )
    
    # The preprocessing module needs information on the selected subject
    preprocessing_server(
        "preprocess",
        rv_single,
        rv_batch,
        rv_mode,
        rv_active_subject
        )
    
    # The batch module onlyb requires information about the collection
    # And selected subject
    batch_overview_server(
        "batch",
        rv_batch,
        rv_active_subject
        )

    # All remaining modules take the same four values, set them up in a loop
    for tab_id, server_func in (
        ("daily", daily_profile_server),
        ("sleep", sleep_server),
        ("cosinor", cosinor_server),
        ("lids", lids_server),
        ("fractal", fractal_server),
        ("flm", flm_server),
        ("ssa", ssa_server),
        ("circ", circ_models_server),
        ("chat", llm_chat_server)
    ):
        server_func(tab_id, rv_single, rv_batch, rv_mode, rv_active_subject)

    # -----------------------------------------------------------------------
    # Workspace chrome: navigation, menus and status bar
    # -----------------------------------------------------------------------
    @reactive.effect
    @reactive.event(input.cs_nav)
    def _switch_panel():
        """Show the panel picked in the tool rail, a menu or the assistant."""
        ui.update_navset("main_nav", selected=input.cs_nav())

    @reactive.effect
    async def _mark_active_panel():
        """Keep the rail highlight in step with the visible panel."""
        await session.send_custom_message("cs-active", input.main_nav())

    @reactive.effect
    @reactive.event(input.cs_menu)
    def _menu_action():
        action = input.cs_menu()
        if action == "about":
            ui.modal_show(
                ui.modal(
                    ui.p(
                        "circStudio analyses actigraphy and light recordings: "
                        "rest-activity rhythms, sleep scoring and circadian models."
                    ),
                    ui.p(
                        "Open a recording from File, clean it in Preprocessing, "
                        "then pick an analysis from the tool rail on the left.",
                        class_="text-muted",
                    ),
                    title="About circStudio",
                    easy_close=True,
                    footer=ui.modal_button("Close"),
                )
            )

    @render.ui
    def cs_status():
        return status_cells(
            rv_mode(), rv_single(), rv_batch(), rv_active_subject(), input.main_nav()
        )

# Assemble the Shiny app from the UI layout and server logic
# Serve static files (CSS) from app/www
app = App(app_ui, server, static_assets=app_dir / "www")
