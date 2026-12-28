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
"""Property-based tests for the views module."""

from collections.abc import Iterable

import pygeoif.types
from hypothesis import HealthCheck
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.provisional import urls

import fastkml
import fastkml.atom
import fastkml.data
import fastkml.enums
import fastkml.features
import fastkml.gx
import fastkml.links
import fastkml.model
import fastkml.styles
import fastkml.views
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.hypothesis.common import assert_repr_roundtrip
from tests.hypothesis.common import assert_str_roundtrip
from tests.hypothesis.common import assert_str_roundtrip_terse
from tests.hypothesis.common import assert_str_roundtrip_verbose
from tests.hypothesis.strategies import geometries
from tests.hypothesis.strategies import kml_datetimes
from tests.hypothesis.strategies import lat_lon_alt_boxes
from tests.hypothesis.strategies import lods
from tests.hypothesis.strategies import nc_name
from tests.hypothesis.strategies import styles
from tests.hypothesis.strategies import track_items
from tests.hypothesis.strategies import xml_text


class TestLxml(Lxml):
    @given(
        text=st.one_of(st.none(), xml_text(min_size=1)),
        max_lines=st.one_of(
            st.none(),
            st.integers(min_value=0, max_value=2_147_483_647),
        ),
    )
    def test_fuzz_snippet(
        self,
        text: str | None,
        max_lines: int | None,
    ) -> None:
        snippet = fastkml.features.Snippet(text=text, max_lines=max_lines)

        assert_repr_roundtrip(snippet)
        assert_str_roundtrip(snippet)
        assert_str_roundtrip_terse(snippet)
        assert_str_roundtrip_verbose(snippet)

    @given(
        geometry=st.one_of(
            st.none(),
            geometries(),
        ),
    )
    def test_fuzz_placemark_geometry_only(
        self,
        geometry: pygeoif.types.GeoType | pygeoif.types.GeoCollectionType | None,
    ) -> None:
        placemark = fastkml.Placemark(
            geometry=geometry,
        )

        assert_repr_roundtrip(placemark)
        assert_str_roundtrip(placemark)
        assert_str_roundtrip_terse(placemark)
        assert_str_roundtrip_verbose(placemark)

    @given(
        view=st.one_of(
            st.builds(
                fastkml.views.Camera,
                longitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-180,
                    max_value=180,
                ).filter(lambda x: x != 0),
                latitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-90,
                    max_value=90,
                ).filter(lambda x: x != 0),
                altitude=st.floats(allow_nan=False, allow_infinity=False).filter(
                    lambda x: x != 0,
                ),
            ),
            st.builds(
                fastkml.views.LookAt,
                longitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-180,
                    max_value=180,
                ).filter(lambda x: x != 0),
                latitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-90,
                    max_value=90,
                ).filter(lambda x: x != 0),
                altitude=st.floats(allow_nan=False, allow_infinity=False).filter(
                    lambda x: x != 0,
                ),
            ),
        ),
        times=st.one_of(
            st.builds(
                fastkml.TimeStamp,
                timestamp=kml_datetimes(),
            ),
            st.builds(
                fastkml.TimeSpan,
                begin=kml_datetimes(),
                end=kml_datetimes(),
            ),
        ),
        region=st.one_of(
            st.none(),
            st.builds(
                fastkml.views.Region,
                lat_lon_alt_box=lat_lon_alt_boxes(),
                lod=lods(),
            ),
        ),
    )
    def test_fuzz_placemark_view_times(
        self,
        view: fastkml.Camera | fastkml.LookAt | None,
        times: fastkml.TimeSpan | fastkml.TimeStamp | None,
        region: fastkml.views.Region | None,
    ) -> None:
        placemark = fastkml.Placemark(
            view=view,
            times=times,
            region=region,
        )

        assert_repr_roundtrip(placemark)
        assert_str_roundtrip(placemark)
        assert_str_roundtrip_terse(placemark)
        assert_str_roundtrip_verbose(placemark)

    @given(
        address=st.one_of(
            st.none(),
            xml_text(min_size=1).filter(lambda x: x.strip() != ""),
        ),
        phone_number=st.one_of(
            st.none(),
            xml_text(min_size=1).filter(lambda x: x.strip() != ""),
        ),
        snippet=st.one_of(
            st.none(),
            st.builds(
                fastkml.features.Snippet,
                text=xml_text(min_size=1, max_size=256).filter(
                    lambda x: x.strip() != "",
                ),
                max_lines=st.integers(min_value=1, max_value=20),
            ),
        ),
        description=st.one_of(st.none(), xml_text()),
    )
    def test_fuzz_placemark_str(
        self,
        address: str | None,
        phone_number: str | None,
        snippet: fastkml.features.Snippet | None,
        description: str | None,
    ) -> None:
        placemark = fastkml.Placemark(
            address=address,
            phone_number=phone_number,
            snippet=snippet,
            description=description,
        )

        assert_repr_roundtrip(placemark)
        assert_str_roundtrip(placemark)
        assert_str_roundtrip_terse(placemark)
        assert_str_roundtrip_verbose(placemark)

    @given(
        id=st.one_of(st.none(), nc_name()),
        target_id=st.one_of(st.none(), nc_name()),
        name=st.one_of(st.none(), xml_text()),
        visibility=st.one_of(st.none(), st.booleans()),
        isopen=st.one_of(st.none(), st.booleans()),
        atom_link=st.one_of(
            st.none(),
            st.builds(
                fastkml.atom.Link,
                href=urls(),
            ),
        ),
        atom_author=st.one_of(
            st.none(),
            st.builds(
                fastkml.atom.Author,
                name=xml_text(min_size=1, max_size=256).filter(
                    lambda x: x.strip() != "",
                ),
            ),
        ),
    )
    def test_fuzz_placemark_atom(
        self,
        id: str | None,
        target_id: str | None,
        name: str | None,
        visibility: bool | None,
        isopen: bool | None,
        atom_link: fastkml.atom.Link | None,
        atom_author: fastkml.atom.Author | None,
    ) -> None:
        placemark = fastkml.Placemark(
            id=id,
            target_id=target_id,
            name=name,
            visibility=visibility,
            isopen=isopen,
            atom_link=atom_link,
            atom_author=atom_author,
        )

        assert_repr_roundtrip(placemark)
        assert_str_roundtrip(placemark)
        assert_str_roundtrip_terse(placemark)
        assert_str_roundtrip_verbose(placemark)

    @given(
        kml_geometry=st.one_of(
            st.builds(
                fastkml.gx.Track,
                altitude_mode=st.sampled_from(fastkml.enums.AltitudeMode),
                track_items=st.lists(
                    track_items(),
                    min_size=1,
                    max_size=5,
                ),
            ),
            st.builds(
                fastkml.gx.MultiTrack,
                altitude_mode=st.one_of(
                    st.sampled_from(fastkml.enums.AltitudeMode),
                ),
                tracks=st.lists(
                    st.builds(
                        fastkml.gx.Track,
                        track_items=st.lists(
                            track_items(),
                            min_size=1,
                            max_size=3,
                        ),
                    ),
                    min_size=1,
                    max_size=3,
                ),
            ),
        ),
    )
    def test_fuzz_placemark_gx_track(
        self,
        kml_geometry: fastkml.gx.Track | fastkml.gx.MultiTrack,
    ) -> None:
        placemark = fastkml.Placemark(
            kml_geometry=kml_geometry,
        )

        assert_repr_roundtrip(placemark)
        assert_str_roundtrip(placemark)
        assert_str_roundtrip_terse(placemark)
        assert_str_roundtrip_verbose(placemark)

    @given(
        extended_data=st.builds(
            fastkml.ExtendedData,
            elements=st.tuples(
                st.builds(
                    fastkml.data.Data,
                    name=xml_text().filter(lambda x: x.strip() != ""),
                    value=xml_text().filter(lambda x: x.strip() != ""),
                    display_name=st.one_of(st.none(), xml_text()),
                ),
                st.builds(
                    fastkml.SchemaData,
                    schema_url=urls(),
                    data=st.lists(
                        st.builds(
                            fastkml.data.SimpleData,
                            name=xml_text().filter(lambda x: x.strip() != ""),
                            value=xml_text().filter(lambda x: x.strip() != ""),
                        ),
                        min_size=1,
                        max_size=3,
                    ),
                ),
            ),
        ),
    )
    def test_fuzz_placemark_extended_data(
        self,
        extended_data: fastkml.ExtendedData | None,
    ) -> None:
        placemark = fastkml.Placemark(
            extended_data=extended_data,
        )

        assert_repr_roundtrip(placemark)
        assert_str_roundtrip(placemark)
        assert_str_roundtrip_terse(placemark)
        assert_str_roundtrip_verbose(placemark)

    @given(
        style_url=st.one_of(
            st.none(),
            st.builds(
                fastkml.StyleUrl,
                url=urls(),
            ),
        ),
        styles=st.one_of(
            st.none(),
            st.tuples(
                st.builds(
                    fastkml.Style,
                    styles=st.lists(
                        styles(),
                        min_size=1,
                        max_size=1,
                    ),
                ),
                st.builds(
                    fastkml.styles.StyleMap,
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
                ),
            ),
        ),
    )
    def test_fuzz_placemark_styles(
        self,
        style_url: fastkml.StyleUrl | None,
        styles: Iterable[fastkml.Style | fastkml.StyleMap] | None,
    ) -> None:
        placemark = fastkml.Placemark(
            style_url=style_url,
            styles=styles,
        )

        assert_repr_roundtrip(placemark)
        assert_str_roundtrip(placemark)
        assert_str_roundtrip_terse(placemark)
        assert_str_roundtrip_verbose(placemark)

    @given(
        model=st.builds(
            fastkml.model.Model,
            altitude_mode=st.sampled_from(fastkml.enums.AltitudeMode),
            location=st.builds(
                fastkml.model.Location,
                latitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-90,
                    max_value=90,
                ).filter(lambda x: x != 0),
                longitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-180,
                    max_value=180,
                ).filter(lambda x: x != 0),
                altitude=st.floats(allow_nan=False, allow_infinity=False).filter(
                    lambda x: x != 0,
                ),
            ),
            link=st.builds(fastkml.Link, href=urls()),
        ),
    )
    def test_fuzz_placemark_model(
        self,
        model: fastkml.model.Model,
    ) -> None:
        placemark = fastkml.Placemark(
            kml_geometry=model,
        )

        assert_repr_roundtrip(placemark)
        assert_str_roundtrip(placemark)
        assert_str_roundtrip_terse(placemark)
        assert_str_roundtrip_verbose(placemark)

    @given(
        refresh_visibility=st.one_of(st.none(), st.booleans()),
        fly_to_view=st.one_of(st.none(), st.booleans()),
        link=st.one_of(
            st.none(),
            st.builds(
                fastkml.links.Link,
                href=urls(),
            ),
        ),
    )
    def test_network_link(
        self,
        refresh_visibility: bool | None,
        fly_to_view: bool | None,
        link: fastkml.links.Link | None,
    ) -> None:
        """Test NetworkLink object with optional parameters."""
        network_link = fastkml.features.NetworkLink(
            refresh_visibility=refresh_visibility,
            fly_to_view=fly_to_view,
            link=link,
        )

        assert network_link.refresh_visibility == refresh_visibility
        assert network_link.fly_to_view == fly_to_view
        assert network_link.link == link

        assert_repr_roundtrip(network_link)
        assert_str_roundtrip(network_link)
        assert_str_roundtrip_terse(network_link)
        assert_str_roundtrip_verbose(network_link)


class TestPyuppsala(Pyuppsala, TestLxml):
    # Reusing `TestLxml`'s hypothesis-wrapped test method (rather than
    # duplicating its `@given` strategy and body) makes hypothesis flag
    # `HealthCheck.differing_executors`, since the same underlying test
    # function is now invoked from two classes. That's exactly what's
    # happening here, deliberately, so it's suppressed rather than avoided.
    test_fuzz_snippet = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_snippet)
    test_fuzz_placemark_geometry_only = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_placemark_geometry_only)
    test_fuzz_placemark_view_times = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_placemark_view_times)
    test_fuzz_placemark_str = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_placemark_str)
    test_fuzz_placemark_atom = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_placemark_atom)
    test_fuzz_placemark_gx_track = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_placemark_gx_track)
    test_fuzz_placemark_extended_data = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_placemark_extended_data)
    test_fuzz_placemark_styles = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_placemark_styles)
    test_fuzz_placemark_model = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_placemark_model)
    test_network_link = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_network_link)


class TestLeptris(Leptris, TestLxml):
    """Test with leptris."""
