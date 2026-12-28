# Copyright (C) 2024  Christian Ledermann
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
"""Property-based tests for the styles module."""

from collections.abc import Iterable

from hypothesis import HealthCheck
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.provisional import urls

import fastkml
import fastkml.enums
import fastkml.links
import fastkml.styles
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.hypothesis.common import assert_repr_roundtrip
from tests.hypothesis.common import assert_str_roundtrip
from tests.hypothesis.common import assert_str_roundtrip_terse
from tests.hypothesis.common import assert_str_roundtrip_verbose
from tests.hypothesis.strategies import kml_colors
from tests.hypothesis.strategies import nc_name
from tests.hypothesis.strategies import styles
from tests.hypothesis.strategies import xml_text


class TestLxml(Lxml):
    @given(
        url=st.one_of(st.none(), urls()),
    )
    def test_fuzz_style_url(
        self,
        url: str | None,
    ) -> None:
        style_url = fastkml.StyleUrl(
            url=url,
        )

        assert_repr_roundtrip(style_url)
        assert_str_roundtrip(style_url)
        assert_str_roundtrip_terse(style_url)
        assert_str_roundtrip_verbose(style_url)

    @given(
        x=st.one_of(st.none(), st.floats(allow_nan=False, allow_infinity=False)),
        y=st.one_of(st.none(), st.floats(allow_nan=False, allow_infinity=False)),
        xunits=st.one_of(st.none(), st.sampled_from(fastkml.enums.Units)),
        yunits=st.one_of(st.none(), st.sampled_from(fastkml.enums.Units)),
    )
    def test_fuzz_hot_spot(
        self,
        x: float | None,
        y: float | None,
        xunits: fastkml.enums.Units | None,
        yunits: fastkml.enums.Units | None,
    ) -> None:
        hot_spot = fastkml.styles.HotSpot(
            x=x,
            y=y,
            xunits=xunits,
            yunits=yunits,
        )

        assert_repr_roundtrip(hot_spot)
        assert_str_roundtrip(hot_spot)
        assert_str_roundtrip_terse(hot_spot)
        assert_str_roundtrip_verbose(hot_spot)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        color=st.one_of(st.none(), kml_colors()),
        color_mode=st.one_of(st.none(), st.sampled_from(fastkml.enums.ColorMode)),
        scale=st.one_of(st.none(), st.floats(allow_nan=False, allow_infinity=False)),
        heading=st.one_of(
            st.none(),
            st.floats(
                allow_nan=False,
                allow_infinity=False,
                min_value=0,
                max_value=360,
            ),
        ),
        icon=st.one_of(
            st.none(),
            st.builds(
                fastkml.links.Icon,
                href=urls(),
            ),
        ),
        hot_spot=st.one_of(
            st.none(),
            st.builds(
                fastkml.styles.HotSpot,
                x=st.floats(allow_nan=False, allow_infinity=False).filter(
                    lambda x: x != 0,
                ),
                xunits=st.one_of(st.none(), st.sampled_from(fastkml.enums.Units)),
                y=st.floats(allow_nan=False, allow_infinity=False).filter(
                    lambda x: x != 0,
                ),
                yunits=st.one_of(st.none(), st.sampled_from(fastkml.enums.Units)),
            ),
        ),
    )
    def test_fuzz_icon_style(
        self,
        id: str | None,
        target_id: str | None,
        color: str | None,
        color_mode: fastkml.enums.ColorMode | None,
        scale: float | None,
        heading: float | None,
        icon: fastkml.links.Icon | None,
        hot_spot: fastkml.styles.HotSpot | None,
    ) -> None:
        icon_style = fastkml.IconStyle(
            id=id,
            target_id=target_id,
            color=color,
            color_mode=color_mode,
            scale=scale,
            heading=heading,
            icon=icon,
            hot_spot=hot_spot,
        )

        assert_repr_roundtrip(icon_style)
        assert_str_roundtrip(icon_style)
        assert_str_roundtrip_terse(icon_style)
        # the IconStyle does only allow for simple Icons, thats why
        # assert_str_roundtrip_verbose fails at this time

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        color=st.one_of(st.none(), kml_colors()),
        color_mode=st.one_of(st.none(), st.sampled_from(fastkml.enums.ColorMode)),
        width=st.one_of(
            st.none(),
            st.floats(allow_nan=False, allow_infinity=False, min_value=0),
        ),
    )
    def test_fuzz_line_style(
        self,
        id: str | None,
        target_id: str | None,
        color: str | None,
        color_mode: fastkml.enums.ColorMode | None,
        width: float | None,
    ) -> None:
        line_style = fastkml.LineStyle(
            id=id,
            target_id=target_id,
            color=color,
            color_mode=color_mode,
            width=width,
        )

        assert_repr_roundtrip(line_style)
        assert_str_roundtrip(line_style)
        assert_str_roundtrip_terse(line_style)
        assert_str_roundtrip_verbose(line_style)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        color=st.one_of(st.none(), kml_colors()),
        color_mode=st.one_of(st.none(), st.sampled_from(fastkml.enums.ColorMode)),
        fill=st.one_of(st.none(), st.booleans()),
        outline=st.one_of(st.none(), st.booleans()),
    )
    def test_fuzz_poly_style(
        self,
        id: str | None,
        target_id: str | None,
        color: str | None,
        color_mode: fastkml.enums.ColorMode | None,
        fill: bool | None,
        outline: bool | None,
    ) -> None:
        poly_style = fastkml.PolyStyle(
            id=id,
            target_id=target_id,
            color=color,
            color_mode=color_mode,
            fill=fill,
            outline=outline,
        )

        assert_repr_roundtrip(poly_style)
        assert_str_roundtrip(poly_style)
        assert_str_roundtrip_terse(poly_style)
        assert_str_roundtrip_verbose(poly_style)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        color=st.one_of(st.none(), kml_colors()),
        color_mode=st.one_of(st.none(), st.sampled_from(fastkml.enums.ColorMode)),
        scale=st.one_of(
            st.none(),
            st.floats(allow_nan=False, allow_infinity=False, min_value=0),
        ),
    )
    def test_fuzz_label_style(
        self,
        id: str | None,
        target_id: str | None,
        color: str | None,
        color_mode: fastkml.enums.ColorMode | None,
        scale: float | None,
    ) -> None:
        label_style = fastkml.LabelStyle(
            id=id,
            target_id=target_id,
            color=color,
            color_mode=color_mode,
            scale=scale,
        )

        assert_repr_roundtrip(label_style)
        assert_str_roundtrip(label_style)
        assert_str_roundtrip_terse(label_style)
        assert_str_roundtrip_verbose(label_style)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        bg_color=st.one_of(st.none(), kml_colors()),
        text_color=st.one_of(st.none(), kml_colors()),
        text=st.one_of(st.none(), xml_text()),
        display_mode=st.one_of(st.none(), st.sampled_from(fastkml.enums.DisplayMode)),
    )
    def test_fuzz_balloon_style(
        self,
        id: str | None,
        target_id: str | None,
        bg_color: str | None,
        text_color: str | None,
        text: str | None,
        display_mode: fastkml.enums.DisplayMode | None,
    ) -> None:
        balloon_style = fastkml.BalloonStyle(
            id=id,
            target_id=target_id,
            bg_color=bg_color,
            text_color=text_color,
            text=text,
            display_mode=display_mode,
        )

        assert_repr_roundtrip(balloon_style)
        assert_str_roundtrip(balloon_style)
        assert_str_roundtrip_terse(balloon_style)
        assert_str_roundtrip_verbose(balloon_style)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        styles=st.one_of(
            st.none(),
            st.tuples(
                st.builds(
                    fastkml.styles.IconStyle,
                    color=kml_colors(),
                    color_mode=st.sampled_from(fastkml.enums.ColorMode),
                    scale=st.floats(allow_nan=False, allow_infinity=False),
                    heading=st.floats(
                        allow_nan=False,
                        allow_infinity=False,
                        min_value=0,
                        max_value=360,
                    ),
                    icon=st.builds(fastkml.links.Icon, href=urls()),
                ),
                st.builds(
                    fastkml.styles.LabelStyle,
                    color=kml_colors().filter(lambda x: x != "ffffffff"),
                    color_mode=st.sampled_from(fastkml.enums.ColorMode),
                    scale=st.floats(allow_nan=False, allow_infinity=False),
                ),
                st.builds(
                    fastkml.styles.LineStyle,
                    color=kml_colors().filter(lambda x: x != "ffffffff"),
                    color_mode=st.sampled_from(fastkml.enums.ColorMode),
                    width=st.floats(allow_nan=False, allow_infinity=False, min_value=0),
                ),
                st.builds(
                    fastkml.styles.PolyStyle,
                    color=kml_colors().filter(lambda x: x != "ffffffff"),
                    color_mode=st.sampled_from(fastkml.enums.ColorMode),
                    fill=st.booleans(),
                    outline=st.booleans(),
                ),
                st.builds(
                    fastkml.styles.BalloonStyle,
                    bg_color=kml_colors(),
                    text_color=kml_colors(),
                    text=xml_text(min_size=1, max_size=256).filter(
                        lambda x: x.strip() != "",
                    ),
                    display_mode=st.sampled_from(fastkml.enums.DisplayMode),
                ),
            ),
        ),
    )
    def test_fuzz_style(
        self,
        id: str | None,
        target_id: str | None,
        styles: Iterable[
            fastkml.BalloonStyle
            | fastkml.IconStyle
            | fastkml.LabelStyle
            | fastkml.LineStyle
            | fastkml.PolyStyle
        ]
        | None,
    ) -> None:
        style = fastkml.Style(id=id, target_id=target_id, styles=styles)

        assert_repr_roundtrip(style)
        assert_str_roundtrip(style)
        assert_str_roundtrip_terse(style)
        # assert_str_roundtrip_verbose disabled because of IconStyle

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        styles=st.one_of(
            st.none(),
            st.tuples(
                st.builds(
                    fastkml.styles.LabelStyle,
                    color=kml_colors().filter(lambda x: x != "ffffffff"),
                    color_mode=st.sampled_from(fastkml.enums.ColorMode),
                    scale=st.floats(allow_nan=False, allow_infinity=False),
                ),
                st.builds(
                    fastkml.styles.LineStyle,
                    color=kml_colors().filter(lambda x: x != "ffffffff"),
                    color_mode=st.sampled_from(fastkml.enums.ColorMode),
                    width=st.floats(allow_nan=False, allow_infinity=False, min_value=0),
                ),
                st.builds(
                    fastkml.styles.PolyStyle,
                    color=kml_colors().filter(lambda x: x != "ffffffff"),
                    color_mode=st.sampled_from(fastkml.enums.ColorMode),
                    fill=st.booleans(),
                    outline=st.booleans(),
                ),
                st.builds(
                    fastkml.styles.BalloonStyle,
                    bg_color=kml_colors(),
                    text_color=kml_colors(),
                    text=xml_text(min_size=1, max_size=256).filter(
                        lambda x: x.strip() != "",
                    ),
                    display_mode=st.sampled_from(fastkml.enums.DisplayMode),
                ),
            ),
        ),
    )
    def test_fuzz_styles_no_icon_style(
        self,
        id: str | None,
        target_id: str | None,
        styles: Iterable[
            fastkml.BalloonStyle
            | fastkml.LabelStyle
            | fastkml.LineStyle
            | fastkml.PolyStyle
        ]
        | None,
    ) -> None:
        style = fastkml.Style(id=id, target_id=target_id, styles=styles)

        assert_repr_roundtrip(style)
        assert_str_roundtrip(style)
        assert_str_roundtrip_terse(style)
        assert_str_roundtrip_verbose(style)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        key=st.sampled_from(fastkml.enums.PairKey),
        style=st.one_of(
            st.builds(
                fastkml.StyleUrl,
                url=urls(),
            ),
            st.builds(
                fastkml.Style,
                styles=st.lists(
                    styles(),
                    min_size=1,
                    max_size=1,
                ),
            ),
        ),
    )
    def test_fuzz_pair(
        self,
        id: str | None,
        target_id: str | None,
        key: fastkml.enums.PairKey | None,
        style: fastkml.StyleUrl | fastkml.Style | None,
    ) -> None:
        pair = fastkml.styles.Pair(id=id, target_id=target_id, key=key, style=style)

        assert_repr_roundtrip(pair)
        assert_str_roundtrip(pair)
        assert_str_roundtrip_terse(pair)
        assert_str_roundtrip_verbose(pair)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        pairs=st.one_of(
            st.none(),
            st.lists(
                st.builds(
                    fastkml.styles.Pair,
                    key=st.sampled_from(fastkml.enums.PairKey),
                    style=st.one_of(
                        st.builds(
                            fastkml.StyleUrl,
                            url=urls(),
                        ),
                        st.builds(
                            fastkml.Style,
                            styles=st.lists(
                                styles(),
                                min_size=1,
                                max_size=1,
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )
    def test_fuzz_style_map_one_pair(
        self,
        id: str | None,
        target_id: str | None,
        pairs: tuple[fastkml.styles.Pair] | None,
    ) -> None:
        style_map = fastkml.StyleMap(id=id, target_id=target_id, pairs=pairs)

        assert_repr_roundtrip(style_map)
        assert_str_roundtrip(style_map)
        assert_str_roundtrip_terse(style_map)
        assert_str_roundtrip_verbose(style_map)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        pairs=st.tuples(
            st.builds(
                fastkml.styles.Pair,
                key=st.just(fastkml.enums.PairKey.normal),
                style=st.one_of(
                    st.builds(
                        fastkml.StyleUrl,
                        url=urls(),
                    ),
                    st.builds(
                        fastkml.Style,
                        styles=st.lists(
                            styles(),
                            min_size=1,
                            max_size=1,
                        ),
                    ),
                ),
            ),
            st.builds(
                fastkml.styles.Pair,
                key=st.just(fastkml.enums.PairKey.highlight),
                style=st.one_of(
                    st.builds(
                        fastkml.StyleUrl,
                        url=urls(),
                    ),
                    st.builds(
                        fastkml.Style,
                        styles=st.lists(
                            styles(),
                            min_size=1,
                            max_size=1,
                        ),
                    ),
                ),
            ),
        ),
    )
    def test_fuzz_style_map_pairs(
        self,
        id: str | None,
        target_id: str | None,
        pairs: tuple[fastkml.styles.Pair] | None,
    ) -> None:
        style_map = fastkml.StyleMap(id=id, target_id=target_id, pairs=pairs)

        assert_repr_roundtrip(style_map)
        assert_str_roundtrip(style_map)
        assert_str_roundtrip_terse(style_map)
        assert_str_roundtrip_verbose(style_map)


class TestPyuppsala(Pyuppsala, TestLxml):
    # Reusing `TestLxml`'s hypothesis-wrapped test methods (rather than
    # duplicating their `@given` strategies and bodies) makes hypothesis flag
    # `HealthCheck.differing_executors`, since the same underlying test
    # function is now invoked from two classes. That's exactly what's
    # happening here, deliberately, so it's suppressed rather than avoided.
    test_fuzz_style_url = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_style_url)
    test_fuzz_hot_spot = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_hot_spot)
    test_fuzz_icon_style = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_icon_style)
    test_fuzz_line_style = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_line_style)
    test_fuzz_poly_style = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_poly_style)
    test_fuzz_label_style = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_label_style)
    test_fuzz_balloon_style = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_balloon_style)
    test_fuzz_style = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_style)
    test_fuzz_styles_no_icon_style = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_styles_no_icon_style)
    test_fuzz_pair = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_pair)
    test_fuzz_style_map_one_pair = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_style_map_one_pair)
    test_fuzz_style_map_pairs = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_style_map_pairs)


class TestLeptris(Leptris, TestLxml):
    """Test with leptris."""
