#################################################################################################
#                                                                                               #
# Rolls-Royce Matplotlib theme, figure furniture and CLI banner for the qc-cfd tools.           #
#                                                                                               #
# Copyright 2024 Rolls-Royce plc                                                                #
#                                                                                               #
# Redistribution and use in source and binary forms, with or without modification, are          #
# permitted provided that the following conditions are met:                                     #
#                                                                                               #
# 1. Redistributions of source code must retain the above copyright notice, this list of        #
#    conditions and the following disclaimer.                                                   #
# 2. Redistributions in binary form must reproduce the above copyright notice, this list of     #
#    conditions and the following disclaimer in the documentation and/or other materials        #
#    provided with the distribution.                                                            #
# 3. Neither the name of the copyright holder nor the names of its contributors may be used to  #
#    endorse or promote products derived from this software without specific prior written      #
#    permission.                                                                                #
#                                                                                               #
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS   #
# OR IMPLIED  WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF              #
# MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE    #
# COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,     #
# EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE #
# GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED    #
# AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING     #
# NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED  #
# OF THE POSSIBILITY OF SUCH DAMAGE.                                                            #
#                                                                                               #
#################################################################################################

import os
from pathlib import Path

import matplotlib as mpl
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.offsetbox import AnnotationBbox, OffsetImage

RR_BLUE = "#10069F"
RR_BLUE_LIGHT = "#5B57C4"
RR_INK = "#111111"
RR_SURFACE = "#F2F2F4"
RR_BORDER = "#E5E5EA"
RR_WHITE = "#FFFFFF"

# Qualitative series: RR blue first, then supporting tints and neutrals.
RR_SERIES = [RR_BLUE, "#00A3E0", RR_BLUE_LIGHT, "#6E6E73", "#8FB8DE", "#2D2D6B"]

# Sequential map for contour/field plots: white surface through to RR blue.
RR_CMAP = LinearSegmentedColormap.from_list(
    "rolls_royce", [RR_WHITE, "#B9C4EC", "#5B57C4", RR_BLUE, "#080357"]
)

LOGO_PATH = Path(__file__).resolve().parent.parent / "docs" / "assets" / "rolls-royce-logo.png"

PRODUCT_NAME = "Rolls-Royce Quantum CFD Toolkit"

# Left edge of the badge, as a fraction of the figure width.
LOGO_MARGIN = 0.02

_SANS_STACK = [
    "Inter",
    "Montserrat",
    "DejaVu Sans",
    "Liberation Sans",
    "Arial",
    "sans-serif",
]

_theme_applied = False


def apply_theme():
    """Apply the Rolls-Royce Matplotlib theme to the global rcParams."""
    global _theme_applied

    try:
        mpl.colormaps.register(RR_CMAP, name="rolls_royce")
    except ValueError:
        pass

    mpl.rcParams.update(
        {
            "figure.facecolor": RR_WHITE,
            "figure.edgecolor": RR_WHITE,
            "figure.dpi": 110,
            "savefig.facecolor": RR_WHITE,
            "savefig.dpi": 150,
            "savefig.bbox": "standard",
            "axes.facecolor": RR_WHITE,
            "axes.edgecolor": RR_BORDER,
            "axes.labelcolor": RR_INK,
            "axes.titlecolor": RR_BLUE,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.titlepad": 12,
            "axes.labelsize": 11,
            "axes.linewidth": 1.0,
            "axes.grid": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.prop_cycle": mpl.cycler(color=RR_SERIES),
            "grid.color": RR_BORDER,
            "grid.linewidth": 0.8,
            "grid.alpha": 0.9,
            "image.cmap": "rolls_royce",
            "font.family": "sans-serif",
            "font.sans-serif": _SANS_STACK,
            "font.size": 11,
            "text.color": RR_INK,
            "xtick.color": RR_INK,
            "ytick.color": RR_INK,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "legend.frameon": False,
            "legend.fontsize": 10,
            "lines.linewidth": 2.0,
            "lines.markersize": 5,
        }
    )
    _theme_applied = True


def install():
    """Apply the theme once, idempotently. Safe to call from any entry point."""
    if not _theme_applied:
        apply_theme()


def title(text):
    """Prefix a plot or report title with the Rolls-Royce product name."""
    return "Rolls-Royce | " + text


def logo_image():
    """Return the Rolls-Royce badge as an image array, or None if unavailable."""
    if not LOGO_PATH.is_file():
        return None
    return mpimg.imread(LOGO_PATH)


def brand_figure(fig, heading, subheading=None, watermark=True):
    """Add the Rolls-Royce header band, badge and footer to a figure."""
    install()

    fig.subplots_adjust(top=0.74, bottom=0.15, left=0.14, right=0.96, wspace=0.30, hspace=0.42)
    fig.patch.set_facecolor(RR_WHITE)

    logo_right = _place_logo(fig) if watermark else 0.0
    text_x = max(0.045, logo_right + 0.02)

    fig.text(
        text_x,
        0.94,
        heading,
        color=RR_BLUE,
        fontsize=17,
        fontweight="bold",
        va="center",
        ha="left",
    )
    if subheading:
        fig.text(
            text_x,
            0.885,
            subheading,
            color=RR_INK,
            fontsize=10,
            va="center",
            ha="left",
        )

    fig.add_artist(
        plt.Line2D(
            [0.02, 0.98],
            [0.845, 0.845],
            transform=fig.transFigure,
            color=RR_BLUE,
            linewidth=2.5,
        )
    )
    fig.text(
        0.98,
        0.03,
        PRODUCT_NAME,
        color="#6E6E73",
        fontsize=8,
        ha="right",
        va="bottom",
    )

    return fig


def _place_logo(fig):
    """Draw the badge inside the header band, returning its right edge.

    The badge is sized as a fraction of the figure height and always sits
    above the header rule, so it never lands on top of the axes of a small
    single panel figure.
    """
    logo = logo_image()
    if logo is None:
        return 0.0

    height_fraction = 0.10
    zoom = height_fraction * fig.get_figheight() * 72.0 / logo.shape[0]
    badge = AnnotationBbox(
        OffsetImage(logo, zoom=zoom),
        (LOGO_MARGIN, 0.985),
        xycoords="figure fraction",
        box_alignment=(0.0, 1.0),
        frameon=False,
        pad=0.0,
        zorder=10,
    )
    fig.add_artist(badge)

    aspect = logo.shape[1] / logo.shape[0]
    width_fraction = (
        height_fraction * aspect * fig.get_figheight() / fig.get_figwidth()
    )
    return LOGO_MARGIN + width_fraction


def show_or_save(name, fig=None, outdir=None):
    """Save the figure when a plot directory is configured, otherwise show it.

    The directory is taken from ``outdir`` or the ``RR_PLOT_DIR`` environment
    variable. This lets the interactive scripts run unchanged on a headless
    demo machine.
    """
    fig = fig or plt.gcf()
    target = outdir or os.environ.get("RR_PLOT_DIR")

    if target:
        directory = Path(target)
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / (name if name.endswith(".png") else name + ".png")
        fig.savefig(path)
        plt.close(fig)
        print("saved Rolls-Royce branded plot: " + str(path))
        return path

    plt.show()
    return None


def banner(tool, strapline=""):
    """Return a Rolls-Royce blue CLI banner for a command line tool."""
    blue = "\033[38;2;16;6;159m"
    bold = "\033[1m"
    reset = "\033[0m"
    rule = "\u2500" * 78

    lines = [
        blue + rule + reset,
        blue + bold + "  ROLLS-ROYCE" + reset + blue + "  |  " + tool + reset,
    ]
    if strapline:
        lines.append("  " + strapline)
    lines.append(blue + rule + reset)
    return "\n".join(lines)
