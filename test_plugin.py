import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qgis.core import *
from qgis.PyQt.QtCore import QRectF
from qgis.PyQt.QtWidgets import QMainWindow
app = QgsApplication([], True); app.initQgis()
print(Qgis.QGIS_VERSION)
import layout_checklist
from layout_checklist.checks import check_layout, ROUGH_NAME, SOURCE_WORDS

P = QgsProject.instance(); P.setCrs(QgsCoordinateReferenceSystem("EPSG:27700"))
layer = QgsVectorLayer("Point?crs=EPSG:27700", "Bus stops", "memory"); assert layer.isValid()
P.addMapLayer(layer)
def new(name):
    l = QgsPrintLayout(P); l.initializeDefaults(); l.setName(name); assert P.layoutManager().addLayout(l); return l
def put(l, item, x, y, w, h):
    l.addLayoutItem(item); item.attemptSetSceneRect(QRectF(x, y, w, h)); return item
def label(l, text, size, y):
    i = QgsLayoutItemLabel(l); i.setText(text); f = QgsTextFormat(); f.setSize(size); f.setSizeUnit(QgsUnitTypes.RenderUnit.RenderPoints); i.setTextFormat(f)
    return put(l, i, 10, y, 150, 10)
def state(l): return {r.name: r.state for r in check_layout(l)}
def amap(l, x=10, crs=None):
    m = put(l, QgsLayoutItemMap(l), x, 30, 100, 100); m.setExtent(QgsRectangle(4e5, 1e5, 5e5, 2e5))
    if crs: m.setCrs(QgsCoordinateReferenceSystem(crs))
    return m

empty = new("Empty"); s = state(empty); print(s)
assert s["Map"] == s["Title"] == s["Legend"] == s["Scale"] == s["Data source"] == "missing" and s["North arrow"] == "look" and s["Page edges"] == "ok"

good = new("Good"); m = amap(good)
title = label(good, "Bus stops in Leeds, 2026", 20, 5); src = label(good, "Source: Department for Transport, 2026", 8, 180)
leg = QgsLayoutItemLegend(good); leg.setLinkedMap(m); put(good, leg, 150, 30, 50, 50)
bar = QgsLayoutItemScaleBar(good); bar.setLinkedMap(m); put(good, bar, 150, 100, 50, 10); 
arrow = QgsLayoutItemPicture(good); arrow.setPicturePath(":/images/north_arrows/layout_default_north_arrow.svg"); put(good, arrow, 220, 30, 15, 15)
for r in check_layout(good): print("  ", r.state, r.name, "-", r.detail)
assert set(state(good).values()) == {"ok"}, state(good)

m.setCrs(QgsCoordinateReferenceSystem("EPSG:4326")); assert state(good)["Projection"] == "look"
m.setCrs(QgsCoordinateReferenceSystem("EPSG:3857")); assert state(good)["Projection"] == "look"
m.setCrs(QgsCoordinateReferenceSystem("EPSG:27700"))
title.setText("Lorem ipsum"); assert state(good)["Title"] == "look"
title.setText("Map"); assert state(good)["Title"] == "look"
title.setText("<b>Bus stops</b> in Leeds"); assert state(good)["Title"] == "ok"
title.setVisibility(False); assert state(good)["Title"] == "missing"; title.setVisibility(True)
layer.setName("bus_stops_v2.shp"); leg.updateLegend(); assert state(good)["Legend"] == "look"; layer.setName("Bus stops")
f = src.textFormat(); f.setSize(5); src.setTextFormat(f); assert state(good)["Text size"] == "look"
arrow.attemptSetSceneRect(QRectF(290, 30, 15, 15)); assert state(good)["Page edges"] == "look"; arrow.attemptSetSceneRect(QRectF(220, 30, 15, 15))
good.renderContext().setDpi(96); assert state(good)["Export resolution"] == "look"; good.renderContext().setDpi(300)
amap(good, 120); r = [x for x in check_layout(good) if x.name == "Scale"][0]; assert r.state == "look" and len(r.items) == 1
bar.setLinkedMap(None); assert state(good)["Scale"] == "look"; bar.setLinkedMap(m)
for t in ["Source: ONS", "© OpenStreetMap contributors", "Contains OS data", "Data: DfT"]: assert SOURCE_WORDS.search(t), t
for t in ["Bus stops in Leeds", "Resources in Kent", "Creditable walks"]: assert not SOURCE_WORDS.search(t), t
for t in ["roads_2019", "study area.shp", "Layer 2"]: assert ROUGH_NAME.search(t), t
for t in ["Main roads", "Study area", "Final score by ward"]: assert not ROUGH_NAME.search(t), t

class Iface:
    def __init__(s): s.w = QMainWindow(); s.log = []
    def mainWindow(s): return s.w
    def __getattr__(s, n): return lambda *a: s.log.append(n)
i = Iface(); p = layout_checklist.classFactory(i); p.initGui(); p.run(); d = p.dialog
assert d.layouts.count() == 2 and d.tree.topLevelItemCount() == 10
d.layouts.setCurrentText("Good"); d.grab().save(sys.argv[1]); print(d.summary.text()); assert "Good" in d.as_text()
row = [d.tree.topLevelItem(k) for k in range(10) if d.tree.topLevelItem(k).text(0) == "Scale"][0]; d.show_items(row)
assert "openLayoutDesigner" in i.log and len(good.selectedLayoutItems()) == 1
P.layoutManager().clear(); d.refresh(); assert "no print layout" in d.summary.text() and d.tree.topLevelItemCount() == 0
p.run(); p.unload(); assert p.dialog is None
print("ALL PASSED"); sys.stdout.flush(); os._exit(0)
