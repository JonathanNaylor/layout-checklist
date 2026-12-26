"""The checks. Nothing here changes the layout."""
import re
from collections import namedtuple

from qgis.core import (
    QgsLayoutItem,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemPage,
    QgsLayoutItemPicture,
    QgsLayoutItemScaleBar,
    QgsLayerTreeLayer,
    QgsUnitTypes,
)

OK, LOOK, MISSING = "ok", "look", "missing"
Result = namedtuple("Result", "state name detail items")

SOURCE_WORDS = re.compile(
    r"\b(sources?|data from|copyright|credits?|contains\b.*\bdata|"
    r"openstreetmap|ordnance survey|digimap)\b|\bdata\s*:|©|\(c\)",
    re.IGNORECASE,
)
ROUGH_NAME = re.compile(r"_|\.(shp|gpkg|geojson|tif|csv)$|\b(final|copy|temp|layer)\s*\d*$", re.IGNORECASE)
MIN_FONT = 7
MIN_DPI = 300


def plain(text):
    return " ".join(re.sub(r"<[^>]+>", " ", text or "").split())


def font_points(label):
    text_format = label.textFormat()
    if text_format.sizeUnit() == QgsUnitTypes.RenderUnit.RenderPoints:
        return text_format.size()
    return None


def of_type(layout, kind):
    return [i for i in layout.items() if isinstance(i, kind) and i.isVisible()]


def check_layout(layout):
    maps = of_type(layout, QgsLayoutItemMap)
    labels = of_type(layout, QgsLayoutItemLabel)
    texts = [(label, plain(label.currentText())) for label in labels]
    return [
        check_map(maps),
        check_title(texts),
        check_legend(of_type(layout, QgsLayoutItemLegend)),
        check_scale(of_type(layout, QgsLayoutItemScaleBar), maps),
        check_projection(maps),
        check_north(of_type(layout, QgsLayoutItemPicture)),
        check_source(texts),
        check_text_size(texts),
        check_page_edges(layout),
        check_resolution(layout),
    ]


def check_map(maps):
    name = "Map"
    if not maps:
        return Result(MISSING, name, "There is no map on this layout.", [])
    empty = [m for m in maps if not m.layersToRender()]
    if empty:
        return Result(LOOK, name, "A map has no visible layers.", empty)
    return Result(OK, name, "The map has visible layers.", [])


def check_title(texts):
    name = "Title"
    filled = [(label, text) for label, text in texts if text]
    if not filled:
        return Result(MISSING, name, "Add a title that says what, where and when.", [])
    left_over = [label for label, text in filled if text.lower().startswith("lorem ipsum")]
    if left_over:
        return Result(LOOK, name, "A label still has the starting text \"Lorem ipsum\".", left_over)
    sizes = [(font_points(label) or 0, label, text) for label, text in filled if not SOURCE_WORDS.search(text)]
    if not sizes:
        return Result(MISSING, name, "The only text looks like a data source. Add a title.", [])
    size, label, text = max(sizes, key=lambda s: s[0])
    if len(text.split()) < 3:
        return Result(LOOK, name, "\"%s\" is very short for a title. Say what, where and when." % text, [label])
    return Result(OK, name, "Largest text: \"%s\"." % (text if len(text) <= 80 else text[:77] + "..."), [])


def legend_names(legend):
    names = []
    for node in legend.model().rootGroup().findLayers():
        if isinstance(node, QgsLayerTreeLayer):
            names.append(node.customProperty("legend/title-label") or node.name())
    return names


def check_legend(legends):
    name = "Legend"
    if not legends:
        return Result(MISSING, name, "Add a legend, unless every symbol is explained in another way.", [])
    unlinked = [i for i in legends if i.linkedMap() is None]
    if unlinked:
        return Result(LOOK, name, "A legend is not linked to a map.", unlinked)
    rough = [n for legend in legends for n in legend_names(legend) if ROUGH_NAME.search(n)]
    if rough:
        return Result(LOOK, name, "These look like file names. Give them readable names: %s." % ", ".join(rough[:5]), legends)
    return Result(OK, name, "The legend is linked and its names are readable.", [])


def check_scale(bars, maps):
    name = "Scale"
    if not bars:
        return Result(MISSING, name, "Add a scale bar.", [])
    unlinked = [b for b in bars if b.linkedMap() is None]
    if unlinked:
        return Result(LOOK, name, "A scale bar is not linked to a map, so it may be wrong.", unlinked)
    linked = {b.linkedMap().uuid() for b in bars}
    if len(maps) > 1 and len(linked) < len(maps):
        return Result(LOOK, name, "There are %d maps, but %d with a scale bar. Small locator maps may not need one."
                      % (len(maps), len(linked)), [m for m in maps if m.uuid() not in linked])
    return Result(OK, name, "The scale bar is linked to a map.", [])


def check_projection(maps):
    name = "Projection"
    if not maps:
        return Result(LOOK, name, "Not checked, because there is no map.", [])
    for item in maps:
        crs = item.crs()
        if not crs.isValid():
            return Result(LOOK, name, "A map has no coordinate reference system.", [item])
        if crs.isGeographic():
            return Result(LOOK, name, "%s uses degrees, so distances and shapes are stretched. "
                          "Use a projected system for your study area." % crs.authid(), [item])
        if crs.authid() in ("EPSG:3857", "EPSG:900913"):
            return Result(LOOK, name, "Web Mercator (%s) stretches areas and distances away from the equator. "
                          "Use a local system, such as EPSG:27700 for Great Britain." % crs.authid(), [item])
    return Result(OK, name, "%s is a projected system. Check that it suits your study area." % maps[0].crs().authid(), [])


def check_north(pictures):
    name = "North arrow"
    for picture in pictures:
        path = picture.picturePath().lower()
        if "north" in path or "arrow" in path or "wind_rose" in path or picture.linkedMap() is not None:
            return Result(OK, name, "A north arrow was found.", [])
    return Result(LOOK, name, "No north arrow was found. Many assignments expect one.", [])


def check_source(texts):
    name = "Data source"
    if any(SOURCE_WORDS.search(text) for _, text in texts):
        return Result(OK, name, "A source or credit was found.", [])
    return Result(MISSING, name, "Say where the data came from, for example \"Source: Ordnance Survey, 2026\".", [])


def check_text_size(texts):
    name = "Text size"
    small = [label for label, text in texts if text and font_points(label) and font_points(label) < MIN_FONT]
    if small:
        return Result(LOOK, name, "Some labels are smaller than %d pt and may be hard to read in print." % MIN_FONT, small)
    return Result(OK, name, "No label is smaller than %d pt." % MIN_FONT, [])


def check_page_edges(layout):
    name = "Page edges"
    pages = [p.sceneBoundingRect() for p in layout.pageCollection().pages()]
    outside = []
    for item in layout.items():
        if not isinstance(item, QgsLayoutItem) or isinstance(item, QgsLayoutItemPage) or not item.isVisible():
            continue
        rect = item.mapRectToScene(item.rect())
        if not any(page.adjusted(-0.5, -0.5, 0.5, 0.5).contains(rect) for page in pages):
            outside.append(item)
    if outside:
        return Result(LOOK, name, "%d item(s) go past the edge of the page." % len(outside), outside)
    return Result(OK, name, "Everything is inside the page.", [])


def check_resolution(layout):
    name = "Export resolution"
    dpi = layout.renderContext().dpi()
    if dpi < MIN_DPI:
        return Result(LOOK, name, "The export is set to %d dpi. Use %d dpi for print." % (dpi, MIN_DPI), [])
    return Result(OK, name, "The export is set to %d dpi." % dpi, [])
