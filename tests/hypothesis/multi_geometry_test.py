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

"""Property based tests of the Geometry classes."""

from __future__ import annotations

from hypothesis import HealthCheck
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st
from pygeoif.geometry import GeometryCollection
from pygeoif.geometry import LinearRing
from pygeoif.geometry import LineString
from pygeoif.geometry import MultiLineString
from pygeoif.geometry import MultiPoint
from pygeoif.geometry import MultiPolygon
from pygeoif.geometry import Point
from pygeoif.geometry import Polygon
from pygeoif.hypothesis.strategies import epsg4326
from pygeoif.hypothesis.strategies import geometry_collections
from pygeoif.hypothesis.strategies import multi_line_strings
from pygeoif.hypothesis.strategies import multi_points
from pygeoif.hypothesis.strategies import multi_polygons

import fastkml.geometry
from fastkml.enums import AltitudeMode
from fastkml.enums import Verbosity
from fastkml.validator import validate
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.hypothesis.strategies import nc_name

eval_locals = {
    "Point": Point,
    "Polygon": Polygon,
    "LineString": LineString,
    "LinearRing": LinearRing,
    "AltitudeMode": AltitudeMode,
    "MultiPoint": MultiPoint,
    "MultiLineString": MultiLineString,
    "MultiPolygon": MultiPolygon,
    "GeometryCollection": GeometryCollection,
    "fastkml": fastkml,
}


common_geometry = {
    "id": st.one_of(st.none(), nc_name()),
    "target_id": st.one_of(st.none(), nc_name()),
    "extrude": st.one_of(st.none(), st.booleans()),
    "tessellate": st.one_of(st.none(), st.booleans()),
    "altitude_mode": st.one_of(
        st.none(),
        st.sampled_from(AltitudeMode),
    ),
}


_SIMPLE_GEOMETRIES = (
    fastkml.geometry.Point,
    fastkml.geometry.LineString,
    fastkml.geometry.Polygon,
)


def _test_repr_roundtrip(
    geometry: fastkml.geometry.MultiGeometry,
    cls: type[MultiPoint | MultiLineString | MultiPolygon | GeometryCollection],
) -> None:
    new_g = eval(repr(geometry), {}, eval_locals)  # noqa: S307

    assert geometry == new_g
    if geometry:
        assert type(new_g.geometry) is cls
    assert validate(element=new_g.etree_element())


def _test_geometry_str_roundtrip(
    geometry: fastkml.geometry.MultiGeometry,
    *,
    cls: type[MultiPoint | MultiLineString | MultiPolygon],
    extrude: bool | None,
    tessellate: bool | None,
    altitude_mode: AltitudeMode | None,
) -> None:
    new_g = fastkml.geometry.MultiGeometry.from_string(geometry.to_string())

    assert geometry.to_string() == new_g.to_string()
    assert geometry == new_g
    if not geometry:
        return
    assert new_g.geometry
    assert geometry.geometry
    assert type(new_g.geometry) is cls
    for g1, g2 in zip(new_g.kml_geometries, geometry.kml_geometries, strict=False):
        assert isinstance(g1, _SIMPLE_GEOMETRIES)
        assert isinstance(g2, _SIMPLE_GEOMETRIES)
        assert g1.extrude == g2.extrude == extrude
        assert g1.altitude_mode == g2.altitude_mode == altitude_mode
        if not isinstance(g1, fastkml.geometry.Point):
            assert not isinstance(g2, fastkml.geometry.Point)
            assert g1.tessellate == g2.tessellate == tessellate
    assert validate(element=new_g.etree_element())


def _test_geometry_str_roundtrip_terse(
    geometry: fastkml.geometry.MultiGeometry,
    *,
    cls: type[MultiPoint | MultiLineString | MultiPolygon],
    extrude: bool | None,
    tessellate: bool | None,
    altitude_mode: AltitudeMode | None,
) -> None:
    new_g = fastkml.geometry.MultiGeometry.from_string(
        geometry.to_string(verbosity=Verbosity.terse),
    )

    assert geometry.to_string(verbosity=Verbosity.verbose) == new_g.to_string(
        verbosity=Verbosity.verbose,
    )
    if not geometry:
        return
    assert new_g.geometry
    assert geometry.geometry
    assert type(new_g.geometry) is cls
    for new, orig in zip(new_g.kml_geometries, geometry.kml_geometries, strict=False):
        assert isinstance(new, _SIMPLE_GEOMETRIES)
        assert isinstance(orig, _SIMPLE_GEOMETRIES)
        if extrude:
            assert new.extrude == orig.extrude == extrude
        else:
            assert new.extrude is None
        if altitude_mode == AltitudeMode.clamp_to_ground:
            assert new.altitude_mode is None
        else:
            assert new.altitude_mode == orig.altitude_mode == altitude_mode
        if not isinstance(new, fastkml.geometry.Point):
            assert not isinstance(orig, fastkml.geometry.Point)
            if tessellate:
                assert new.tessellate == orig.tessellate == tessellate
            else:
                assert new.tessellate is None
    assert validate(element=new_g.etree_element())


def _test_geometry_str_roundtrip_verbose(
    geometry: fastkml.geometry.MultiGeometry,
    *,
    cls: type[MultiPoint | MultiLineString | MultiPolygon],
    extrude: bool | None,
    tessellate: bool | None,
    altitude_mode: AltitudeMode | None,
) -> None:
    new_g = fastkml.geometry.MultiGeometry.from_string(
        geometry.to_string(verbosity=Verbosity.verbose),
    )

    assert geometry.to_string(verbosity=Verbosity.terse) == new_g.to_string(
        verbosity=Verbosity.terse,
    )
    if not geometry:
        return
    assert new_g.geometry
    assert geometry.geometry
    assert type(new_g.geometry) is cls
    for new, orig in zip(new_g.kml_geometries, geometry.kml_geometries, strict=False):
        if isinstance(new, fastkml.geometry.MultiGeometry):  # pragma: no cover
            continue  # pragma: no cover
        assert isinstance(new, _SIMPLE_GEOMETRIES)
        assert isinstance(orig, _SIMPLE_GEOMETRIES)
        if extrude:
            assert new.extrude == orig.extrude == extrude
        else:
            assert new.extrude is False
        if altitude_mode is None:
            assert new.altitude_mode == AltitudeMode.clamp_to_ground
        else:
            assert new.altitude_mode == orig.altitude_mode == altitude_mode
        if not isinstance(new, fastkml.geometry.Point):
            assert not isinstance(orig, fastkml.geometry.Point)
            if tessellate:
                assert new.tessellate == orig.tessellate == tessellate
            else:
                assert new.tessellate is False
    validate(element=new_g.etree_element())


class TestLxml(Lxml):
    """Validation requires lxml."""

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_points(srs=epsg4326),
        ),
    )
    @settings(deadline=1_000)
    def test_multipoint_repr_roundtrip(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiPoint | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_repr_roundtrip(multi_geometry, MultiPoint)

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_points(srs=epsg4326),
        ),
    )
    def test_multipoint_str_roundtrip(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiPoint | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip(
            multi_geometry,
            cls=MultiPoint,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_points(srs=epsg4326),
        ),
    )
    def test_multipoint_str_roundtrip_terse(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiPoint | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip_terse(
            multi_geometry,
            cls=MultiPoint,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_points(srs=epsg4326),
        ),
    )
    def test_multipoint_str_roundtrip_verbose(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiPoint | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip_verbose(
            multi_geometry,
            cls=MultiPoint,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_line_strings(srs=epsg4326),
        ),
    )
    def test_multilinestring_repr_roundtrip(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiLineString | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_repr_roundtrip(multi_geometry, MultiLineString)

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_line_strings(srs=epsg4326),
        ),
    )
    def test_multilinestring_str_roundtrip(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiLineString | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip(
            multi_geometry,
            cls=MultiLineString,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_line_strings(srs=epsg4326),
        ),
    )
    def test_multilinestring_str_roundtrip_terse(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiLineString | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip_terse(
            multi_geometry,
            cls=MultiLineString,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_line_strings(srs=epsg4326),
        ),
    )
    def test_multilinestring_str_roundtrip_verbose(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiLineString | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip_verbose(
            multi_geometry,
            cls=MultiLineString,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_polygons(srs=epsg4326),
        ),
    )
    def test_multipolygon_repr_roundtrip(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiPolygon | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_repr_roundtrip(multi_geometry, MultiPolygon)

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_polygons(srs=epsg4326),
        ),
    )
    def test_multipolygon_str_roundtrip(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiPolygon | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip(
            multi_geometry,
            cls=MultiPolygon,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_polygons(srs=epsg4326),
        ),
    )
    def test_multipolygon_str_roundtrip_terse(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiPolygon | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip_terse(
            multi_geometry,
            cls=MultiPolygon,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            multi_polygons(srs=epsg4326),
        ),
    )
    def test_multipolygon_str_roundtrip_verbose(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: MultiPolygon | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        _test_geometry_str_roundtrip_verbose(
            multi_geometry,
            cls=MultiPolygon,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
        )

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            geometry_collections(srs=epsg4326),
        ),
    )
    def test_geometrycollection_repr_roundtrip(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: GeometryCollection | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        new_mg = eval(repr(multi_geometry), {}, eval_locals)  # noqa: S307

        assert multi_geometry == new_mg
        if geometry:
            assert isinstance(
                new_mg.geometry,
                (GeometryCollection, MultiPolygon, MultiLineString, MultiPoint),
            )
        else:
            assert not new_mg

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            geometry_collections(srs=epsg4326),
        ),
    )
    def test_geometrycollection_str_roundtrip(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: GeometryCollection | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        new_mg = fastkml.geometry.MultiGeometry.from_string(
            multi_geometry.to_string(),
        )

        if geometry:
            assert isinstance(
                new_mg.geometry,
                (GeometryCollection, MultiPolygon, MultiLineString, MultiPoint),
            )
        else:
            assert not new_mg

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            geometry_collections(srs=epsg4326),
        ),
    )
    def test_geometrycollection_str_roundtrip_terse(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: GeometryCollection | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        new_mg = fastkml.geometry.MultiGeometry.from_string(
            multi_geometry.to_string(verbosity=Verbosity.terse),
        )

        if geometry:
            assert isinstance(
                new_mg.geometry,
                (GeometryCollection, MultiPolygon, MultiLineString, MultiPoint),
            )
        else:
            assert not new_mg

    @given(
        **common_geometry,
        geometry=st.one_of(
            st.none(),
            geometry_collections(srs=epsg4326),
        ),
    )
    def test_geometrycollection_str_roundtrip_verbose(
        self,
        id: str | None,
        target_id: str | None,
        extrude: bool | None,
        tessellate: bool | None,
        altitude_mode: AltitudeMode | None,
        geometry: GeometryCollection | None,
    ) -> None:
        multi_geometry = fastkml.geometry.MultiGeometry(
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
        )

        new_mg = fastkml.geometry.MultiGeometry.from_string(
            multi_geometry.to_string(verbosity=Verbosity.verbose),
        )

        if geometry:
            assert isinstance(
                new_mg.geometry,
                (GeometryCollection, MultiPolygon, MultiLineString, MultiPoint),
            )
        else:
            assert not new_mg


class TestPyuppsala(Pyuppsala, TestLxml):
    # Reusing `TestLxml`'s hypothesis-wrapped test methods (rather than
    # duplicating their `@given` strategies and bodies) makes hypothesis flag
    # `HealthCheck.differing_executors`, since the same underlying test
    # function is now invoked from two classes. That's exactly what's
    # happening here, deliberately, so it's suppressed rather than avoided.
    #
    # `test_multipoint_repr_roundtrip` additionally already carries an
    # explicit `@settings(deadline=1_000)`, and hypothesis refuses to apply
    # `@settings` twice to the same function object (it raises
    # `InvalidArgument`). The function object is shared between `TestLxml`
    # and `TestPyuppsala` regardless (that's the whole reason
    # `differing_executors` needs suppressing), so its settings are merged
    # in place - preserving `deadline=1_000` - rather than via the
    # `@settings` decorator.
    _multipoint_repr_roundtrip = TestLxml.test_multipoint_repr_roundtrip
    _multipoint_repr_roundtrip._hypothesis_internal_use_settings = settings(
        _multipoint_repr_roundtrip._hypothesis_internal_use_settings,
        suppress_health_check=[HealthCheck.differing_executors],
    )
    test_multipoint_repr_roundtrip = _multipoint_repr_roundtrip
    del _multipoint_repr_roundtrip
    test_multipoint_str_roundtrip = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multipoint_str_roundtrip)
    test_multipoint_str_roundtrip_terse = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multipoint_str_roundtrip_terse)
    test_multipoint_str_roundtrip_verbose = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multipoint_str_roundtrip_verbose)
    test_multilinestring_repr_roundtrip = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multilinestring_repr_roundtrip)
    test_multilinestring_str_roundtrip = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multilinestring_str_roundtrip)
    test_multilinestring_str_roundtrip_terse = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multilinestring_str_roundtrip_terse)
    test_multilinestring_str_roundtrip_verbose = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multilinestring_str_roundtrip_verbose)
    test_multipolygon_repr_roundtrip = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multipolygon_repr_roundtrip)
    test_multipolygon_str_roundtrip = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multipolygon_str_roundtrip)
    test_multipolygon_str_roundtrip_terse = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multipolygon_str_roundtrip_terse)
    test_multipolygon_str_roundtrip_verbose = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_multipolygon_str_roundtrip_verbose)
    test_geometrycollection_repr_roundtrip = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_geometrycollection_repr_roundtrip)
    test_geometrycollection_str_roundtrip = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_geometrycollection_str_roundtrip)
    test_geometrycollection_str_roundtrip_terse = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_geometrycollection_str_roundtrip_terse)
    test_geometrycollection_str_roundtrip_verbose = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_geometrycollection_str_roundtrip_verbose)


class TestLeptris(Leptris, TestLxml):
    """Test with leptris."""
