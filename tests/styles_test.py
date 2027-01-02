# Copyright (C) 2021 - 2022  Christian Ledermann
#
# This library is free software; you can redistribute it and/or modify it under
# the terms of the GNU Lesser General Public License as published by the Free
# Software Foundation; either version 2.1 of the License, or (at your option)
# any later version.
#
# This library is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
# FOR A PARTICULAR PURPOSE.  See the GNU Lesser General Public License for more
# details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this library; if not, write to the Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301 USA

"""Test the styles classes."""

import pytest

import fastkml
from fastkml import links
from fastkml import styles
from fastkml.containers import Document
from fastkml.enums import ColorMode
from fastkml.enums import DisplayMode
from fastkml.enums import PairKey
from fastkml.enums import Units
from fastkml.enums import Verbosity
from fastkml.exceptions import KMLParseError
from fastkml.features import Placemark
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_style_url(self) -> None:
        url = styles.StyleUrl(url="#style-0")

        serialized = url.to_string()

        assert '<kml:styleUrl xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        assert ">#style-0</kml:styleUrl>" in serialized

    def test_style_url_read(self) -> None:
        url = styles.StyleUrl.from_string(
            '<kml:styleUrl xmlns:kml="http://www.opengis.net/kml/2.2"'
            ' id="id-0" targetId="target-0">#style-0</kml:styleUrl>',
        )

        assert url.url == "#style-0"

    def test_icon_style(self) -> None:
        icons = styles.IconStyle(
            id="id-0",
            target_id="target-0",
            color="ff0000ff",
            color_mode=ColorMode("random"),
            scale=1.0,
            heading=0,
            icon=links.Icon(href="http://example.com/icon.png"),
        )

        serialized = icons.to_string()

        assert icons.icon_href == "http://example.com/icon.png"
        assert '<kml:IconStyle xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        assert 'id="id-0"' in serialized
        assert 'targetId="target-0"' in serialized
        assert "<kml:color>ff0000ff</kml:color>" in serialized
        assert "<kml:colorMode>random</kml:colorMode>" in serialized
        assert "<kml:scale>1.0</kml:scale>" in serialized
        assert "<kml:heading>0</kml:heading>" in serialized
        assert "<kml:Icon>" in serialized
        assert "<kml:href>http://example.com/icon.png</kml:href>" in serialized
        assert "</kml:Icon>" in serialized
        assert "</kml:IconStyle>" in serialized

    @staticmethod
    @pytest.mark.parametrize(
        "icon_style",
        [
            styles.IconStyle(scale=0.0),
            styles.IconStyle(scale=1.0),
            styles.IconStyle(heading=0.0),
            styles.IconStyle(heading=90.0),
            styles.IconStyle(color="ff0000ff"),
            styles.IconStyle(color_mode=ColorMode.random),
            styles.IconStyle(hot_spot=styles.HotSpot(x=0.5, y=0.0)),
            styles.IconStyle(hot_spot=styles.HotSpot(x=0.0)),
            styles.IconStyle(hot_spot=styles.HotSpot(yunits=Units.pixels)),
        ],
    )
    def test_icon_style_without_icon(icon_style: styles.IconStyle) -> None:
        style = styles.Style(id="marker", styles=[icon_style])
        place = Placemark(style_url=styles.StyleUrl(url="#marker"))
        document = Document(styles=[style], features=[place])

        restored = Document.from_string(document.to_string())

        assert restored.styles == [style]
        assert restored.features == [place]

    @staticmethod
    @pytest.mark.parametrize("child", ["<Icon/>", "<scale>1.0</scale>"])
    @pytest.mark.parametrize("verbosity", list(Verbosity))
    def test_shared_style_with_defaults_remains_addressable(
        child: str,
        verbosity: Verbosity,
    ) -> None:
        document = Document.from_string(
            '<Document xmlns="http://www.opengis.net/kml/2.2">'
            f'<Style id="marker"><IconStyle>{child}</IconStyle></Style>'
            "<Placemark><styleUrl>#marker</styleUrl></Placemark></Document>",
        )

        # Terse output can omit an explicit default on the first write.
        for _ in range(2):
            document = Document.from_string(document.to_string(verbosity=verbosity))
            assert document.features[0].style_url == styles.StyleUrl(url="#marker")
            assert document.get_style_by_url("#marker") is not None

    @staticmethod
    @pytest.mark.parametrize("hot_spot", [None, styles.HotSpot()])
    def test_empty_icon_style_is_omitted(hot_spot: styles.HotSpot | None) -> None:
        style = styles.Style(styles=[styles.IconStyle(hot_spot=hot_spot)])

        assert not style
        assert "IconStyle" not in style.to_string()

    def test_icon_style_icon_href(self) -> None:
        icons = styles.IconStyle(
            icon_href="http://example.com/icon.png",
        )

        assert icons.icon
        assert icons.icon.href == "http://example.com/icon.png"

    def test_icon_style_icon_and_href(self) -> None:
        icons = styles.IconStyle(
            icon=links.Icon(href="http://example1.com/icon.png"),
            icon_href="http://example2.com/icon.png",
        )

        assert icons.icon
        assert icons.icon.href == "http://example1.com/icon.png"

    def test_icon_style_with_hot_spot(self) -> None:
        icon_style = styles.IconStyle(
            ns="{http://www.opengis.net/kml/2.2}",
            id="id-1",
            target_id="target-1",
            color="ff2200ff",
            color_mode=ColorMode.random,
            scale=5.0,
            heading=20.0,
            icon=links.Icon(
                ns="{http://www.opengis.net/kml/2.2}",
                id="icon-id",
                href="",
            ),
            hot_spot=styles.HotSpot(
                ns="{http://www.opengis.net/kml/2.2}",
                x=0.5,
                y=0.7,
                xunits=Units.fraction,
                yunits=Units.inset_pixels,
            ),
        )

        serialized = icon_style.to_string()

        assert "icon-id" not in serialized
        assert "hotSpot" in serialized
        assert 'x="0.5"' in serialized
        assert 'y="0.7"' in serialized
        assert 'xunits="fraction"' in serialized
        assert 'yunits="insetPixels"' in serialized
        assert "Icon>" not in serialized
        assert "href" not in serialized

    def test_hot_spot_to_string_terse_default_units(self) -> None:
        """
        Terse output omits default HotSpot units, keeping compact files lean.

        Source of the rule: fastkml/helpers.py
        """
        hot_spot = styles.HotSpot(
            x=0.5,
            y=0.7,
            xunits=Units.fraction,
            yunits=Units.fraction,
        )

        serialized = hot_spot.to_string(verbosity=Verbosity.terse)

        assert 'y="0.7"' in serialized
        assert "xunits" not in serialized
        assert "yunits" not in serialized

    def test_icon_style_read(self) -> None:
        icons = styles.IconStyle.from_string(
            '<kml:IconStyle xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="id-1" targetId="target-1">'
            "<kml:color>ff2200ff</kml:color><kml:colorMode>random</kml:colorMode>"
            "<kml:scale>5</kml:scale><kml:heading>20</kml:heading><kml:Icon>"
            "<kml:href>http://example.com/icon.png</kml:href></kml:Icon>"
            '<kml:hotSpot x="0.5"  y="0.7" xunits="fraction" yunits="insetPixels"/>'
            "</kml:IconStyle>",
        )

        assert icons.id == "id-1"
        assert icons.target_id == "target-1"
        assert icons.color == "ff2200ff"
        assert icons.color_mode == ColorMode("random")
        assert icons.scale == 5.0
        assert icons.icon
        assert icons.icon.href == "http://example.com/icon.png"
        assert icons.heading == 20.0
        assert icons.hot_spot
        assert icons.hot_spot.x == 0.5
        assert icons.hot_spot.y == 0.7
        assert icons.hot_spot.xunits
        assert icons.hot_spot.yunits
        assert icons.hot_spot.xunits.value == "fraction"
        assert icons.hot_spot.yunits.value == "insetPixels"

    def test_icon_style_with_hot_spot_enum_relaxed(self) -> None:
        icons = styles.IconStyle.from_string(
            '<kml:IconStyle xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="id-1" targetId="target-1">'
            "<kml:color>ff2200ff</kml:color><kml:colorMode>random</kml:colorMode>"
            "<kml:scale>5</kml:scale><kml:heading>20</kml:heading><kml:Icon>"
            "<kml:href>http://example.com/icon.png</kml:href></kml:Icon>"
            '<kml:hotSpot x="0.5"  y="0.7" xunits="Fraction" yunits="Insetpixels"/>'
            "</kml:IconStyle>",
            strict=False,
        )

        assert icons.hot_spot
        assert icons.hot_spot.xunits
        assert icons.hot_spot.yunits
        assert icons.hot_spot.xunits.value == "fraction"
        assert icons.hot_spot.yunits.value == "insetPixels"

    def test_icon_style_with_hot_spot_enum_strict(self) -> None:
        with pytest.raises(KMLParseError):
            styles.IconStyle.from_string(
                '<kml:IconStyle xmlns:kml="http://www.opengis.net/kml/2.2" '
                'id="id-1" targetId="target-1">'
                "<kml:color>ff2200ff</kml:color><kml:colorMode>random</kml:colorMode>"
                "<kml:scale>5</kml:scale><kml:heading>20</kml:heading><kml:Icon>"
                "<kml:href>http://example.com/icon.png</kml:href></kml:Icon>"
                '<kml:hotSpot x="0.5"  y="0.7" xunits="Fraction" yunits="Insetpixels"/>'
                "</kml:IconStyle>",
            )

    def test_line_style(self) -> None:
        lines = styles.LineStyle(
            id="id-0",
            target_id="target-0",
            color="ff0000ff",
            color_mode=ColorMode.normal,
            width=1.2,
        )

        serialized = lines.to_string()

        assert '<kml:LineStyle xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        assert 'id="id-0"' in serialized
        assert 'targetId="target-0"' in serialized
        assert "<kml:color>ff0000ff</kml:color>" in serialized
        assert "<kml:colorMode>normal</kml:colorMode>" in serialized
        assert "<kml:width>1.2</kml:width>" in serialized
        assert "</kml:LineStyle>" in serialized

    def test_line_style_read(self) -> None:
        lines = styles.LineStyle.from_string(
            '<kml:LineStyle xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="id-l0" targetId="target-line">\n'
            "  <kml:color>ffaa00ff</kml:color>\n"
            "  <kml:colorMode>normal</kml:colorMode>\n"
            "  <kml:width>3.0</kml:width>\n"
            "</kml:LineStyle>\n",
        )

        assert lines.id == "id-l0"
        assert lines.target_id == "target-line"
        assert lines.color == "ffaa00ff"
        assert lines.color_mode == ColorMode.normal
        assert lines.width == 3.0

    def test_line_style_to_string_terse_default(self) -> None:
        lines = styles.LineStyle(
            color="ffffffff",
            color_mode=ColorMode.normal,
            width=1.0,
        )

        serialized = lines.to_string(verbosity=Verbosity.terse)

        assert '<kml:LineStyle xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        assert "<kml:color>ffffffff</kml:color>" not in serialized
        assert "<kml:colorMode>normal</kml:colorMode>" not in serialized
        assert "<kml:width>1.0</kml:width>" not in serialized
        assert not styles.LineStyle.from_string(serialized)

    def test_poly_style(self) -> None:
        ps = styles.PolyStyle(
            id="id-0",
            target_id="target-0",
            color="ff0000ff",
            color_mode=ColorMode.random,
            fill=False,
            outline=True,
        )

        serialized = ps.to_string()

        assert '<kml:PolyStyle xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        assert 'id="id-0"' in serialized
        assert 'targetId="target-0"' in serialized
        assert "<kml:color>ff0000ff</kml:color>" in serialized
        assert "<kml:colorMode>random</kml:colorMode>" in serialized
        assert "<kml:fill>0</kml:fill>" in serialized
        assert "<kml:outline>1</kml:outline>" in serialized
        assert "</kml:PolyStyle>" in serialized

    def test_poly_style_read(self) -> None:
        ps = styles.PolyStyle.from_string(
            '<kml:PolyStyle xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="id-1" targetId="target-1">'
            "<kml:color>ffaabbff</kml:color>"
            "<kml:colorMode>normal</kml:colorMode>"
            "<kml:fill>1</kml:fill>"
            "<kml:outline>0</kml:outline>"
            "</kml:PolyStyle>",
        )

        assert ps.id == "id-1"
        assert ps.target_id == "target-1"
        assert ps.color == "ffaabbff"
        assert ps.color_mode == ColorMode.normal
        assert ps.fill == 1
        assert ps.outline == 0

    def test_poly_style_to_string_terse_default(self) -> None:
        ps = styles.PolyStyle(
            color="ffffffff",
            color_mode=ColorMode.normal,
            fill=True,
            outline=True,
        )

        serialized = ps.to_string(verbosity=Verbosity.terse)

        assert '<kml:PolyStyle xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        assert "<kml:color>ffffffff</kml:color>" not in serialized
        assert "<kml:colorMode>normal</kml:colorMode>" not in serialized
        assert "<kml:fill>1</kml:fill>" not in serialized
        assert "<kml:outline>1</kml:outline>" not in serialized
        assert not styles.PolyStyle.from_string(serialized)

    def test_label_style(self) -> None:
        ls = styles.LabelStyle(
            id="id-0",
            target_id="target-0",
            color="ff0000ff",
            color_mode=ColorMode.random,
            scale=1.434,
        )

        serialized = ls.to_string()

        assert (
            '<kml:LabelStyle xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        )
        assert 'id="id-0"' in serialized
        assert 'targetId="target-0"' in serialized
        assert "<kml:color>ff0000ff</kml:color>" in serialized
        assert "<kml:colorMode>random</kml:colorMode>" in serialized
        assert "<kml:scale>1.434</kml:scale>" in serialized
        assert "</kml:LabelStyle>" in serialized

    def test_label_style_read(self) -> None:
        ls = styles.LabelStyle.from_string(
            '<kml:LabelStyle xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="id-1" targetId="target-1">'
            "<kml:color>ff001122</kml:color>"
            "<kml:colorMode>normal</kml:colorMode>"
            "<kml:scale>2.2</kml:scale>"
            "</kml:LabelStyle>",
        )

        assert ls.id == "id-1"
        assert ls.target_id == "target-1"
        assert ls.color == "ff001122"
        assert ls.color_mode == ColorMode.normal
        assert ls.scale == 2.2

    def test_label_style_to_string_terse_default(self) -> None:
        ls = styles.LabelStyle(
            color="ffffffff",
            color_mode=ColorMode.normal,
            scale=1.0,
        )

        serialized = ls.to_string(verbosity=Verbosity.terse)

        assert (
            '<kml:LabelStyle xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        )
        assert "<kml:color>ffffffff</kml:color>" not in serialized
        assert "<kml:colorMode>normal</kml:colorMode>" not in serialized
        assert "<kml:scale>1.0</kml:scale>" not in serialized
        assert not styles.LabelStyle.from_string(serialized)

    def test_balloon_style(self) -> None:
        bs = styles.BalloonStyle(
            id="id-0",
            target_id="target-0",
            bg_color="7fff0000",
            text_color="ff00ff00",
            text="<b>Hello</b>",
            display_mode=DisplayMode.hide,
        )

        serialized = bs.to_string()

        assert (
            '<kml:BalloonStyle xmlns:kml="http://www.opengis.net/kml/2.2"' in serialized
        )
        assert 'id="id-0"' in serialized
        assert 'targetId="target-0">' in serialized
        assert "<kml:bgColor>7fff0000</kml:bgColor>" in serialized
        assert "<kml:textColor>ff00ff00</kml:textColor>" in serialized
        assert "<kml:text>&lt;b&gt;Hello&lt;/b&gt;</kml:text>" in serialized
        assert "<kml:displayMode>hide</kml:displayMode>" in serialized
        assert "</kml:BalloonStyle>" in serialized

    def test_balloon_style_read(self) -> None:
        bs = styles.BalloonStyle.from_string(
            '<kml:BalloonStyle xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="id-7" targetId="target-6">'
            "<kml:bgColor>7fff1144</kml:bgColor>"
            "<kml:textColor>ff11ff22</kml:textColor>"
            "<kml:text>&lt;b&gt;World&lt;/b&gt;</kml:text>"
            "<kml:displayMode>default</kml:displayMode>"
            "</kml:BalloonStyle>",
        )

        assert bs.id == "id-7"
        assert bs.target_id == "target-6"
        assert bs.bg_color == "7fff1144"
        assert bs.text_color == "ff11ff22"
        assert bs.text == "<b>World</b>"
        assert bs.display_mode == DisplayMode.default

    def test_style(self) -> None:
        icons = styles.IconStyle(
            id="id-i0",
            target_id="target-i0",
            color="ff0000ff",
            color_mode=ColorMode.random,
            scale=1.0,
            heading=0,
            icon=links.Icon(href="http://example.com/icon.png"),
        )
        lines = styles.LineStyle(
            id="id-l0",
            target_id="target-l0",
            color="ff0000ff",
            color_mode=ColorMode.normal,
            width=1.0,
        )
        bs = styles.BalloonStyle(
            id="id-b0",
            target_id="target-b0",
            bg_color="7fff0000",
            text_color="ff00ff00",
            text="<b>Hello</b>",
            display_mode=DisplayMode.hide,
        )
        ls = styles.LabelStyle(
            id="id-a0",
            target_id="target-a0",
            color="ff0000ff",
            color_mode=ColorMode.random,
            scale=1.0,
        )
        ps = styles.PolyStyle(
            id="id-p0",
            target_id="target-p0",
            color="ff0000ff",
            color_mode=ColorMode.random,
            fill=False,
            outline=True,
        )
        style = styles.Style(
            id="id-0",
            target_id="target-0",
            styles=[icons, lines, bs, ls, ps],
        )

        serialized = style.to_string()

        assert '<kml:Style xmlns:kml="http://www.opengis.net/kml/2.2" ' in serialized
        assert 'id="id-0" ' in serialized
        assert 'targetId="target-0">' in serialized
        assert "<kml:IconStyle" in serialized
        assert "<kml:Icon>" in serialized
        assert "</kml:Icon>" in serialized
        assert "</kml:IconStyle>" in serialized
        assert "<kml:LineStyle" in serialized
        assert "<kml:BalloonStyle " in serialized
        assert "<kml:LabelStyle " in serialized
        assert "<kml:PolyStyle " in serialized
        assert "</kml:PolyStyle>" in serialized
        assert "</kml:Style>" in serialized

    def test_style_read(self) -> None:
        style = styles.Style.from_string(
            '<kml:Style xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="id-0" targetId="target-0">'
            '<kml:IconStyle id="id-i0" targetId="target-i0">'
            "<kml:color>ff0000ff</kml:color>"
            "<kml:colorMode>random</kml:colorMode>"
            "<kml:scale>1.0</kml:scale>"
            "<kml:heading>0</kml:heading>"
            "<kml:Icon>"
            "<kml:href>http://example.com/icon.png</kml:href>"
            "</kml:Icon>"
            "</kml:IconStyle>"
            '<kml:LineStyle id="id-l0" targetId="target-l0">'
            "<kml:color>ff0000ff</kml:color>"
            "<kml:colorMode>normal</kml:colorMode>"
            "<kml:width>1.0</kml:width>"
            "</kml:LineStyle>"
            '<kml:BalloonStyle id="id-b0" targetId="target-b0">'
            "<kml:bgColor>7fff0000</kml:bgColor>"
            "<kml:textColor>ff00ff00</kml:textColor>"
            "<kml:text>&lt;b&gt;Hello&lt;/b&gt;</kml:text>"
            "<kml:displayMode>hide</kml:displayMode>"
            "</kml:BalloonStyle>"
            '<kml:LabelStyle id="id-a0" targetId="target-a0">'
            "<kml:color>ff0000ff</kml:color>"
            "<kml:colorMode>random</kml:colorMode>"
            "<kml:scale>1.0</kml:scale>"
            "</kml:LabelStyle>"
            '<kml:PolyStyle id="id-p0" targetId="target-p0">'
            "<kml:color>ff0000ff</kml:color>"
            "<kml:colorMode>random</kml:colorMode>"
            "<kml:fill>0</kml:fill>"
            "<kml:outline>1</kml:outline>"
            "</kml:PolyStyle>"
            "</kml:Style>",
        )

        assert style.id == "id-0"
        assert style.target_id == "target-0"

        assert isinstance(style.styles[0], styles.IconStyle)
        assert style.styles[0].id == "id-i0"
        assert style.styles[0].target_id == "target-i0"
        assert style.styles[0].color == "ff0000ff"
        assert style.styles[0].color_mode == ColorMode.random
        assert style.styles[0].scale == 1.0
        assert style.styles[0].heading == 0
        assert style.styles[0].icon
        assert style.styles[0].icon.href == "http://example.com/icon.png"

        assert isinstance(style.styles[1], styles.LabelStyle)
        assert style.styles[1].id == "id-a0"
        assert style.styles[1].target_id == "target-a0"
        assert style.styles[1].color == "ff0000ff"
        assert style.styles[1].color_mode == ColorMode.random
        assert style.styles[1].scale == 1.0

        assert isinstance(style.styles[2], styles.LineStyle)
        assert style.styles[2].id == "id-l0"
        assert style.styles[2].target_id == "target-l0"
        assert style.styles[2].color == "ff0000ff"
        assert style.styles[2].color_mode == ColorMode.normal
        assert style.styles[2].width == 1.0

        assert isinstance(style.styles[3], styles.PolyStyle)
        assert style.styles[3].id == "id-p0"
        assert style.styles[3].target_id == "target-p0"
        assert style.styles[3].color == "ff0000ff"
        assert style.styles[3].color_mode == ColorMode.random
        assert style.styles[3].fill == 0
        assert style.styles[3].outline == 1

        assert isinstance(style.styles[4], styles.BalloonStyle)
        assert style.styles[4].id == "id-b0"
        assert style.styles[4].target_id == "target-b0"
        assert style.styles[4].bg_color == "7fff0000"
        assert style.styles[4].text_color == "ff00ff00"
        assert style.styles[4].text == "<b>Hello</b>"
        assert style.styles[4].display_mode == DisplayMode.hide

    def test_stylemap(self) -> None:  # noqa: PLR0915
        url = styles.StyleUrl(url="#style-0")
        icons = styles.IconStyle(
            id="id-i0",
            target_id="target-i0",
            color="ff0000ff",
            color_mode=ColorMode.random,
            scale=1.0,
            heading=0,
            icon=links.Icon(href="http://example.com/icon.png"),
        )
        lines = styles.LineStyle(
            id="id-l0",
            target_id="target-l0",
            color="ff0000ff",
            color_mode=ColorMode.normal,
            width=1.0,
        )
        bs = styles.BalloonStyle(
            id="id-b0",
            target_id="target-b0",
            bg_color="7fff0000",
            text_color="ff00ff00",
            text="<b>Hello</b>",
            display_mode=DisplayMode.hide,
        )
        ls = styles.LabelStyle(
            id="id-a0",
            target_id="target-a0",
            color="ff0000ff",
            color_mode=ColorMode.random,
            scale=1.0,
        )
        ps = styles.PolyStyle(
            id="id-p0",
            target_id="target-p0",
            color="ff0000ff",
            color_mode=ColorMode.random,
            fill=False,
            outline=True,
        )
        style = styles.Style(
            id="id-0",
            target_id="target-0",
            styles=[icons, lines, bs, ls, ps],
        )
        sm = styles.StyleMap(
            id="id-sm-0",
            target_id="target-sm-0",
            pairs=[
                styles.Pair(key=PairKey.normal, style=url),
                styles.Pair(key=PairKey.highlight, style=style),
            ],
        )

        serialized = sm.to_string()

        assert '<kml:StyleMap xmlns:kml="http://www.opengis.net/kml/2.2" ' in serialized
        assert "<kml:Pair>" in serialized
        assert "<kml:key>normal</kml:key>" in serialized
        assert "<kml:styleUrl" in serialized
        assert "</kml:Pair>" in serialized
        assert "<kml:Pair>" in serialized
        assert "<kml:key>highlight</kml:key>" in serialized
        assert "<kml:Style " in serialized
        assert "<kml:IconStyle " in serialized
        assert "<kml:color>ff0000ff</kml:color>" in serialized
        assert "<kml:colorMode>random</kml:colorMode>" in serialized
        assert "<kml:scale>1.0</kml:scale>" in serialized
        assert "<kml:heading>0</kml:heading>" in serialized
        assert "<kml:Icon>" in serialized
        assert "<kml:href>http://example.com/icon.png</kml:href>" in serialized
        assert "</kml:Icon>" in serialized
        assert "</kml:IconStyle>" in serialized
        assert "<kml:LineStyle " in serialized
        assert "<kml:color>ff0000ff</kml:color>" in serialized
        assert "<kml:colorMode>normal</kml:colorMode>" in serialized
        assert "<kml:width>1.0</kml:width>" in serialized
        assert "</kml:LineStyle>" in serialized
        assert "<kml:BalloonStyle " in serialized
        assert "<kml:bgColor>7fff0000</kml:bgColor>" in serialized
        assert "<kml:textColor>ff00ff00</kml:textColor>" in serialized
        assert "<kml:text>&lt;b&gt;Hello&lt;/b&gt;</kml:text>" in serialized
        assert "<kml:displayMode>hide</kml:displayMode>" in serialized
        assert "</kml:BalloonStyle>" in serialized
        assert "<kml:LabelStyle " in serialized
        assert "<kml:color>ff0000ff</kml:color>" in serialized
        assert "<kml:colorMode>random</kml:colorMode>" in serialized
        assert "<kml:scale>1.0</kml:scale>" in serialized
        assert "</kml:LabelStyle>" in serialized
        assert "<kml:PolyStyle " in serialized
        assert "<kml:color>ff0000ff</kml:color>" in serialized
        assert "<kml:colorMode>random</kml:colorMode>" in serialized
        assert "<kml:fill>0</kml:fill>" in serialized
        assert "<kml:outline>1</kml:outline>" in serialized
        assert "</kml:PolyStyle>" in serialized
        assert "</kml:Style>" in serialized
        assert "</kml:Pair>" in serialized
        assert "</kml:StyleMap>" in serialized

    def test_stylemap_read(self) -> None:
        sm = styles.StyleMap.from_string(
            """
            <kml:StyleMap xmlns:kml="http://www.opengis.net/kml/2.2"
            id="id-sm-0" targetId="target-sm-0">
            <kml:Pair>
                <kml:key>highlight</kml:key>
                <kml:styleUrl id="id-u0" targetId="target-u0">#style-0</kml:styleUrl>
            </kml:Pair>
            <kml:Pair>
                <kml:key>normal</kml:key>
                <kml:Style id="id-0" targetId="target-0">
                    <kml:IconStyle id="id-i0" targetId="target-i0">
                        <kml:color>ff0000ff</kml:color>
                        <kml:colorMode>random</kml:colorMode>
                        <kml:scale>1.0</kml:scale>
                        <kml:heading>0</kml:heading>
                        <kml:Icon>
                            <kml:href>http://example.com/icon.png</kml:href>
                        </kml:Icon>
                    </kml:IconStyle>
                    <kml:LineStyle id="id-l0" targetId="target-l0">
                        <kml:color>ff0000ff</kml:color>
                        <kml:colorMode>normal</kml:colorMode>
                        <kml:width>1.0</kml:width>
                    </kml:LineStyle>
                    <kml:BalloonStyle id="id-b0" targetId="target-b0">
                        <kml:bgColor>7fff0000</kml:bgColor>
                        <kml:textColor>ff00ff00</kml:textColor>
                        <kml:text>&lt;b&gt;Hello&lt;/b&gt;</kml:text>
                        <kml:displayMode>hide</kml:displayMode>
                    </kml:BalloonStyle>
                    <kml:LabelStyle id="id-a0" targetId="target-a0">
                        <kml:color>ff0000ff</kml:color>
                        <kml:colorMode>random</kml:colorMode>
                        <kml:scale>1.0</kml:scale>
                    </kml:LabelStyle>
                    <kml:PolyStyle id="id-p0" targetId="target-p0">
                        <kml:color>ff0000ff</kml:color>
                        <kml:colorMode>random</kml:colorMode>
                        <kml:fill>0</kml:fill>
                        <kml:outline>1</kml:outline>
                    </kml:PolyStyle>
                </kml:Style>
            </kml:Pair>
            </kml:StyleMap>
        """,
        )

        assert sm.id == "id-sm-0"
        assert sm.target_id == "target-sm-0"
        assert isinstance(sm.normal, styles.Style)
        assert sm.normal.id == "id-0"
        assert sm.normal.target_id == "target-0"

    def test_style_map_none_case(self) -> None:
        sm = styles.StyleMap()

        assert sm.normal is None
        assert sm.highlight is None

    def test_balloon_style_without_content_is_falsy(self) -> None:
        """
        Empty balloon styles stay out of the output.

        A BalloonStyle without colours, text or display mode carries no styling
        and must not end up in the user's KML as an empty element.
        """
        bs = styles.BalloonStyle()

        assert not bs

    def test_balloon_style_keeps_namespace(self) -> None:
        """
        Balloon styles stay in the caller's namespace.

        A non-default namespace and extra prefixes must be kept, or the user's
        BalloonStyle is written and looked up in the wrong namespace.
        """
        bs = styles.BalloonStyle(
            ns="{http://earth.google.com/kml/2.1}",
            name_spaces={"custom": "{http://example.com/custom}"},
        )

        assert bs.ns == "{http://earth.google.com/kml/2.1}"
        assert bs.name_spaces["custom"] == "{http://example.com/custom}"

    def test_balloon_style_keeps_extra_kwargs(self) -> None:
        """
        Balloon style extension data is not lost.

        Extension data a user gives to a BalloonStyle must stay on the object,
        or it is silently lost.
        """
        bs = styles.BalloonStyle(custom_attribute="custom value")

        assert bs.custom_attribute == "custom value"

    def test_balloon_style_repr_can_be_evaluated(self) -> None:
        """
        A logged balloon style can be rebuilt.

        A user who logs a BalloonStyle must be able to evaluate the repr to
        rebuild an equal object.
        """
        balloon_style = styles.BalloonStyle(
            id="id-0",
            bg_color="7fff0000",
            text_color="ff00ff00",
            text="Hello",
        )

        restored = eval(repr(balloon_style), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == balloon_style

    def test_hot_spot_keeps_explicit_empty_namespace(self) -> None:
        """
        Plain KML stays plain.

        A hotSpot in un-namespaced KML must stay un-namespaced, or the user's
        document mixes namespaced and plain elements.
        """
        hot_spot = styles.HotSpot(ns="", x=0.5, y=0.5)

        assert hot_spot.ns == ""

    def test_hot_spot_uses_custom_name_spaces(self) -> None:
        """
        Hot spots follow the user's KML namespace.

        A user who supplies their own KML namespace must get the hotSpot written
        in it, not silently in the default one.
        """
        hot_spot = styles.HotSpot(name_spaces={"kml": "{http://example.com/kml}"})

        assert hot_spot.ns == "{http://example.com/kml}"

    def test_hot_spot_keeps_extra_keyword_arguments(self) -> None:
        """
        Hot spot extension data is not lost.

        Extra keyword arguments must stay on the hotSpot, or users' additional
        data is silently lost.
        """
        hot_spot = styles.HotSpot(custom="value")

        assert hot_spot.custom == "value"  # type: ignore[attr-defined]

    def test_icon_style_keeps_namespaces(self) -> None:
        """
        Icon styles stay in the caller's namespace.

        An IconStyle must keep its namespace and prefix map, or documents using
        a non-default KML namespace are rewritten to the default one.
        """
        icons = styles.IconStyle(
            ns="{http://earth.google.com/kml/2.2}",
            name_spaces={"test": "{http://example.com/test}"},
        )

        assert icons.ns == "{http://earth.google.com/kml/2.2}"
        assert icons.name_spaces["test"] == "{http://example.com/test}"

    def test_icon_style_keeps_extra_kwargs(self) -> None:
        """
        Icon style extension data is not lost.

        Extra attributes must be preserved on an IconStyle, or they are silently
        discarded and lost from the repr round-trip.
        """
        icons = styles.IconStyle(custom_attribute="custom value")

        assert icons.custom_attribute == "custom value"

    def test_icon_style_single_icon_source_does_not_warn(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """
        Valid icon input is accepted quietly.

        Users are warned that icon_href is ignored only when icon is given too;
        a single icon source is valid input and raises no warning.
        """
        styles.IconStyle(icon_href="http://example.com/icon.png")
        styles.IconStyle(icon=links.Icon(href="http://example.com/icon.png"))

        assert not caplog.records

    def test_icon_style_icon_href_inherits_namespaces(self) -> None:
        """
        Shortcut icons belong with their parent.

        The Icon made from the icon_href shortcut must share its IconStyle's
        namespaces, or it is written and read inconsistently with its parent.
        """
        icons = styles.IconStyle(
            ns="{http://earth.google.com/kml/2.2}",
            name_spaces={"test": "{http://example.com/test}"},
            icon_href="http://example.com/icon.png",
        )

        assert icons.icon
        assert icons.icon.ns == "{http://earth.google.com/kml/2.2}"
        assert icons.icon.name_spaces["test"] == "{http://example.com/test}"

    def test_label_style_custom_ns(self) -> None:
        """
        Label styles stay in the caller's namespace.

        A LabelStyle must keep an explicit namespace, or authors of
        non-default-namespace documents get it in the standard KML namespace.
        """
        ls = styles.LabelStyle(ns="{http://example.com/ns}")

        assert ls.ns == "{http://example.com/ns}"

    def test_label_style_custom_name_spaces(self) -> None:
        """
        Label styles keep the caller's prefixes.

        Caller-supplied prefixes must stay on a LabelStyle, or users of custom
        or extension namespaces lose them.
        """
        ls = styles.LabelStyle(name_spaces={"ex": "{http://example.com/ns}"})

        assert ls.name_spaces["ex"] == "{http://example.com/ns}"

    def test_label_style_extra_kwargs(self) -> None:
        """
        Label style extension data is not lost.

        Users who extend LabelStyle through the registry must not silently lose
        extra constructor data (docs/registry_and_serialization.md).
        """
        ls = styles.LabelStyle(custom_attribute="custom value")

        assert ls.custom_attribute == "custom value"

    def test_label_style_repr_round_trip(self) -> None:
        """
        A printed label style can be rebuilt.

        Evaluating the repr of a LabelStyle must give an equal one, or it cannot
        be used to reproduce or debug a document's label styling.
        """
        ls = styles.LabelStyle(
            id="id-0",
            target_id="target-0",
            color="ff0000ff",
            scale=1.5,
        )

        restored = eval(repr(ls), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == ls

    def test_line_style_keeps_namespace(self) -> None:
        """
        Line styles stay in the caller's namespace.

        A LineStyle must keep its KML namespace, or users get it written in a
        different namespace than their document uses.
        """
        lines = styles.LineStyle(ns="{http://www.opengis.net/kml/2.1}")

        assert lines.ns == "{http://www.opengis.net/kml/2.1}"

    def test_line_style_keeps_name_spaces(self) -> None:
        """
        Line styles follow the user's mappings.

        A user's namespace mappings must be honoured, or LineStyle elements are
        read and written with the default namespaces instead.
        """
        name_spaces = {"kml": "{http://www.opengis.net/kml/2.1}"}

        lines = styles.LineStyle(name_spaces=name_spaces)

        assert lines.name_spaces["kml"] == "{http://www.opengis.net/kml/2.1}"

    def test_line_style_keeps_extra_kwargs(self) -> None:
        """
        Line style extension data is not lost.

        Extra keyword arguments must stay on a LineStyle, or user-supplied data
        is silently lost.
        """
        lines = styles.LineStyle(custom="value")

        assert lines.custom == "value"

    def test_pair_keeps_explicit_namespace(self) -> None:
        """
        Pairs stay in the caller's namespace.

        A Pair in a non-default namespace must keep it, or users get its element
        emitted in the wrong namespace.
        """
        pair = styles.Pair(ns="{http://example.com/custom}")

        assert pair.ns == "{http://example.com/custom}"

    def test_pair_keeps_custom_name_spaces(self) -> None:
        """
        Pairs keep the caller's prefixes.

        Caller-supplied prefixes must stay available on a Pair, so users of
        custom or extension namespaces can resolve them.
        """
        pair = styles.Pair(name_spaces={"custom": "{http://example.com/custom}"})

        assert pair.name_spaces["custom"] == "{http://example.com/custom}"

    def test_pair_keeps_id_and_target_id(self) -> None:
        """
        Pairs remain identifiable for updates.

        KML's Update mechanism identifies loaded objects by id and targetId, so
        a Pair must preserve both (fastkml/kml_base.py).
        """
        pair = styles.Pair(id="pair-0", target_id="target-0")

        assert pair.id == "pair-0"
        assert pair.target_id == "target-0"

    def test_pair_keeps_additional_keyword_arguments(self) -> None:
        """
        Pair extension data is not lost.

        Extension values a user registers must stay on a Pair instead of being
        silently discarded.
        """
        pair = styles.Pair(custom_attribute="value")

        assert pair.custom_attribute == "value"

    def test_style_keeps_poly_style_with_only_fill_disabled(self) -> None:
        """
        Disabled polygon fill is saved.

        An author who only turns off polygon fill must keep that setting in the
        written file, or viewers draw the fill anyway.
        """
        style = styles.Style(styles=[styles.PolyStyle(fill=False)])

        serialized = style.to_string()

        assert "<kml:fill>0</kml:fill>" in serialized

    def test_poly_style_keeps_namespace(self) -> None:
        """
        Polygon styles stay in the caller's namespace.

        A PolyStyle must keep its KML namespace, or users get it written in a
        different namespace than their document uses.
        """
        ps = styles.PolyStyle(ns="{http://www.opengis.net/kml/2.1}")

        assert ps.ns == "{http://www.opengis.net/kml/2.1}"

    def test_poly_style_keeps_name_spaces(self) -> None:
        """
        Polygon styles follow the user's mappings.

        A user's namespace mappings must be honoured, or the PolyStyle uses the
        default namespaces instead of theirs.
        """
        name_spaces = {"kml": "{http://www.opengis.net/kml/2.1}"}

        ps = styles.PolyStyle(name_spaces=name_spaces)

        assert ps.name_spaces["kml"] == "{http://www.opengis.net/kml/2.1}"

    def test_poly_style_keeps_extra_kwargs(self) -> None:
        """
        Polygon style extension data is not lost.

        Extra keyword arguments must stay on a PolyStyle, or user-supplied data
        is silently lost.
        """
        ps = styles.PolyStyle(custom="value")

        assert ps.custom == "value"

    def test_style_keeps_namespace(self) -> None:
        """
        Styles stay in the caller's namespace.

        A user working in KML 2.1 must get a Style in that namespace, not one
        silently switched to the default 2.2 namespace.
        """
        ns = "{http://earth.google.com/kml/2.1}"
        name_spaces = {"kml": ns}

        style = styles.Style(ns=ns, name_spaces=name_spaces)

        assert style.ns == ns
        assert style.name_spaces["kml"] == ns

    def test_style_keeps_additional_kwargs(self) -> None:
        """
        Style extension data is not lost.

        Users who extend Style through the registry must not lose the extra
        attributes they pass (docs/registry_and_serialization.md).
        """
        style = styles.Style(custom_attribute="value")

        assert style.custom_attribute == "value"

    def test_style_map_keeps_explicit_namespace(self) -> None:
        """
        Style maps stay in the caller's namespace.

        A StyleMap must keep its namespace, including none, or users get KML in
        a different namespace than they asked for.
        """
        style_map = styles.StyleMap(ns="")

        assert style_map.ns == ""

    def test_style_map_keeps_custom_name_spaces(self) -> None:
        """
        Style maps keep the caller's prefixes.

        A StyleMap must keep its namespace mappings, or users with custom or
        non-default namespaces lose them.
        """
        style_map = styles.StyleMap(name_spaces={"custom": "{http://example.com/ns}"})

        assert style_map.name_spaces["custom"] == "{http://example.com/ns}"

    def test_style_map_keeps_additional_keyword_arguments(self) -> None:
        """
        Style map extension data is not lost.

        Extra attributes passed to a StyleMap must be retained, as on other KML
        objects, not silently lost.
        """
        style_map = styles.StyleMap(custom_attribute="value")

        assert style_map.custom_attribute == "value"

    def test_style_url_keeps_explicit_namespace(self) -> None:
        """
        Style references survive other namespaces.

        A styleUrl in the legacy Google Earth namespace must stay in it, or the
        author's KML mixes namespaces and viewers lose the style reference.
        """
        url = styles.StyleUrl(ns="{http://earth.google.com/kml/2.1}", url="#style-0")

        assert url.ns == "{http://earth.google.com/kml/2.1}"

    def test_style_url_keeps_custom_name_spaces(self) -> None:
        """
        Style URLs follow the user's KML namespace.

        A caller who sets the KML namespace through name_spaces must get the
        styleUrl in it, not silently in the default OGC one.
        """
        name_spaces = {"kml": "{http://earth.google.com/kml/2.1}"}

        url = styles.StyleUrl(name_spaces=name_spaces, url="#style-0")

        assert url.name_spaces["kml"] == "{http://earth.google.com/kml/2.1}"
        assert url.ns == "{http://earth.google.com/kml/2.1}"

    def test_color_style_keeps_explicit_namespace(self) -> None:
        """
        Colour styles stay in the caller's namespace.

        A colour style must keep its namespace, including none, or users get KML
        written in a different namespace than they asked for.
        """
        style = styles.LineStyle(ns="")

        assert style.ns == ""

    def test_color_style_keeps_custom_name_spaces(self) -> None:
        """
        Colour styles keep the caller's prefixes.

        A colour style must keep its namespace mappings, or users with custom
        namespaces silently lose them.
        """
        style = styles.LineStyle(name_spaces={"custom": "{http://example.com/ns}"})

        assert style.name_spaces["custom"] == "{http://example.com/ns}"

    def test_color_style_keeps_extra_kwargs(self) -> None:
        """
        Colour style extension data is not lost.

        Extra keyword arguments given to a colour style must be kept as
        attributes, or user-supplied data is silently lost.
        """
        style = styles.LineStyle(custom_attribute="value")

        assert style.custom_attribute == "value"

    def test_style_url_keeps_extra_keyword_arguments(self) -> None:
        """No business rule could be found for this behaviour."""
        url = styles.StyleUrl(url="#style-0", custom="value")

        assert url.custom == "value"

    def test_style_namespace_overrides_name_spaces(self) -> None:
        """An explicit namespace wins over the one in the namespace mapping."""
        ns = "{http://earth.google.com/kml/2.1}"

        style = styles.Style(ns=ns)

        assert style.ns == ns


class TestStyleUsage:
    def test_create_document_style(self) -> None:
        style = styles.Style(
            styles=[
                styles.PolyStyle(
                    color="7f000000",
                    fill=True,
                    outline=True,
                ),
            ],
        )

        doc = Document(styles=[style])

        doc2 = Document()
        doc2.styles.append(style)

        expected = """
            <kml:Document xmlns:kml="http://www.opengis.net/kml/2.2">
              <kml:visibility/>
                <kml:Style>
                  <kml:PolyStyle>
                    <kml:color>7f000000</kml:color>
                    <kml:fill>1</kml:fill>
                    <kml:outline>1</kml:outline>
                  </kml:PolyStyle>
                </kml:Style>
            </kml:Document>
        """

        doc3 = Document.from_string(expected)

        assert doc.to_string() == doc2.to_string()
        assert doc2.to_string() == doc3.to_string()
        assert doc.to_string() == doc3.to_string()

    def test_create_placemark_style(self) -> None:
        style = styles.Style(
            styles=[
                styles.PolyStyle(
                    color="7f000000",
                    fill=True,
                    outline=True,
                ),
            ],
        )

        place = Placemark(styles=[style])

        place2 = Placemark()
        place2.styles.append(style)

        expected = """
            <kml:Placemark xmlns:kml="http://www.opengis.net/kml/2.2">
                <kml:Style>
                  <kml:PolyStyle>
                    <kml:color>7f000000</kml:color>
                    <kml:fill>1</kml:fill>
                    <kml:outline>1</kml:outline>
                  </kml:PolyStyle>
                </kml:Style>
            </kml:Placemark>
        """

        place3 = Placemark.from_string(expected)
        assert place.to_string() == place2.to_string()
        assert place2.to_string() == place3.to_string()
        assert place.to_string() == place3.to_string()


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""
