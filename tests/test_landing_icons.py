import xml.etree.ElementTree as ET

from ui.landing_page import _ICON_PATHS, _icon


def test_landing_icons_are_valid_sized_svg() -> None:
    svg_namespace = "{http://www.w3.org/2000/svg}"

    for name in _ICON_PATHS:
        icon = ET.fromstring(_icon(name))

        assert icon.tag == f"{svg_namespace}svg"
        assert icon.attrib["width"] == "24"
        assert icon.attrib["height"] == "24"
        assert list(icon)
