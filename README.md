# Layout Checklist

A QGIS plugin that checks a print layout before you export it. It lists what is missing and what is worth a second look.

![The checklist window](screenshot.png)

## What it checks

| Check | What it looks for |
| --- | --- |
| Map | A map with visible layers |
| Title | A title that is more than a word or two, with no "Lorem ipsum" left over |
| Legend | A legend linked to a map, without file names such as `roads_v2` |
| Scale | A scale bar linked to each map |
| Projection | A projected system, not degrees or Web Mercator |
| North arrow | A north arrow picture |
| Data source | A label with a source or credit |
| Text size | Labels smaller than 7 pt |
| Page edges | Items that go past the edge of the page |
| Export resolution | At least 300 dpi |

It never changes your layout and does not use the internet.

## How to use it

1. Open a project that has a print layout.
2. Choose **Plugins > Layout Checklist > Check a print layout**.
3. Pick the layout. Double-click a result to select those items in the layout.
4. Fix what you want to fix, then press **Check again**.

**Copy as text** copies the list, for example to send to a supervisor.

## Limits

- The results are prompts, not rules. Your assignment brief comes first.
- It checks that things are there. It cannot tell whether your title, colours or classes are good.
- The data source check looks for words such as "Source" or "Data:" in English.
- Text sizes set in millimetres are not checked.

## Install by hand

Copy the `layout_checklist` folder into your QGIS plugins folder, or zip it and use **Plugins > Manage and Install Plugins > Install from ZIP**. It needs QGIS 3.40 or later, including QGIS 4.

## Tests

`python test_plugin.py screenshot.png`, using the Python that comes with QGIS. The code was written with help from an AI assistant and tested in QGIS 3.44 and 4.4.

## Author and licence

Made by Jonathan Naylor, Academic Consultant at [The Academic Papers UK](https://www.theacademicpapers.co.uk/). Licensed under the GNU General Public License, version 2 or later.
