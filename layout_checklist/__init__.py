def classFactory(iface):
    from .plugin import LayoutChecklistPlugin
    return LayoutChecklistPlugin(iface)
