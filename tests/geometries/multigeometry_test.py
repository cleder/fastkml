# Copyright (C) 2021 - 2023  Christian Ledermann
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

"""Test the geometry classes."""

import pygeoif.geometry as geo
import pytest

from fastkml.enums import AltitudeMode
from fastkml.enums import Verbosity
from fastkml.exceptions import GeometryError
from fastkml.geometry import MultiGeometry
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestMultiPointStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_1_point(self) -> None:
        """Test with one point."""
        p = geo.MultiPoint([(1, 2)])

        mg = MultiGeometry(geometry=p)

        assert "coordinates>1.000000,2.000000</" in mg.to_string(precision=6)
        assert "MultiGeometry>" in mg.to_string()
        assert "Point>" in mg.to_string()

    def test_2_points(self) -> None:
        """Test with two points."""
        p = geo.MultiPoint([(1, 2), (3, 4)])

        mg = MultiGeometry(geometry=p)

        assert "coordinates>1.000000,2.000000</" in mg.to_string(precision=6)
        assert "coordinates>3.000000,4.000000</" in mg.to_string(precision=6)
        assert "MultiGeometry>" in mg.to_string()
        assert "Point>" in mg.to_string()

    def test_2_points_read(self) -> None:
        xml = (
            '<kml:MultiGeometry xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:extrude>0</kml:extrude><kml:tessellate>0</kml:tessellate>"
            "<kml:Point><kml:coordinates>1.000000,2.000000</kml:coordinates></kml:Point>"
            "<kml:Point><kml:coordinates>3.000000,4.000000"
            "</kml:coordinates></kml:Point></kml:MultiGeometry>"
        )

        mg = MultiGeometry.from_string(xml)

        assert mg.geometry == geo.MultiPoint([(1, 2), (3, 4)])

    def test_read_children_without_namespace(self) -> None:
        """
        A KML written without a namespace keeps its MultiGeometry members.

        Otherwise the reader silently loses the map's shapes.
        """
        xml = (
            "<MultiGeometry><Point><coordinates>1.000000,2.000000"
            "</coordinates></Point></MultiGeometry>"
        )

        mg = MultiGeometry.from_string(xml, ns="")

        assert mg.geometry == geo.MultiPoint([(1, 2)])


class TestMultiLineStringStdLibrary(StdLibrary):
    def test_1_linestring(self) -> None:
        """Test with one linestring."""
        p = geo.MultiLineString([[(1, 2), (3, 4)]])

        mg = MultiGeometry(geometry=p)

        assert "coordinates>1.000000,2.000000 3.000000,4.000000</" in mg.to_string(
            precision=6,
        )
        assert "MultiGeometry>" in mg.to_string()
        assert "LineString>" in mg.to_string()

    def test_2_linestrings(self) -> None:
        """Test with two linestrings."""
        p = geo.MultiLineString([[(1, 2), (3, 4)], [(5, 6), (7, 8)]])

        mg = MultiGeometry(geometry=p)

        assert "coordinates>1.000000,2.000000 3.000000,4.000000</" in mg.to_string(
            precision=6,
        )
        assert "coordinates>5.000000,6.000000 7.000000,8.000000</" in mg.to_string(
            precision=6,
        )
        assert "MultiGeometry>" in mg.to_string()
        assert "LineString>" in mg.to_string()

    def test_2_linestrings_read(self) -> None:
        xml = (
            '<kml:MultiGeometry xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:extrude>0</kml:extrude><kml:tessellate>0</kml:tessellate>"
            "<kml:LineString><kml:coordinates>1.000000,2.000000 3.000000,4.000000"
            "</kml:coordinates></kml:LineString><kml:LineString>"
            "<kml:coordinates>5.000000,6.000000 7.000000,8.000000</kml:coordinates>"
            "</kml:LineString></kml:MultiGeometry>"
        )

        mg = MultiGeometry.from_string(xml, ns="")

        assert mg.geometry == geo.MultiLineString([[(1, 2), (3, 4)], [(5, 6), (7, 8)]])

    def test_geometry_namespace_applies_to_child_geometries(self) -> None:
        """A caller's namespace applies to children, or the KML mixes namespaces."""
        p = geo.MultiLineString([[(1, 2), (3, 4)]])

        mg = MultiGeometry(ns="", geometry=p)

        assert mg.kml_geometries[0].ns == ""

    def test_geometry_name_spaces_apply_to_child_geometries(self) -> None:
        """
        A caller's namespace mapping applies to the generated child geometries.

        Otherwise they are written with the default mapping.
        """
        p = geo.MultiLineString([[(1, 2), (3, 4)]])

        mg = MultiGeometry(name_spaces={"ex": "{http://example.com/}"}, geometry=p)

        assert mg.kml_geometries[0].name_spaces["ex"] == "{http://example.com/}"

    def test_geometry_display_options_apply_to_child_geometries(self) -> None:
        """
        extrude, tessellate and altitudeMode are set on each child geometry.

        If lost, the map author's shapes are drawn clamped flat on the ground.
        """
        p = geo.MultiLineString([[(1, 2), (3, 4)]])

        mg = MultiGeometry(
            geometry=p,
            extrude=True,
            tessellate=True,
            altitude_mode=AltitudeMode.absolute,
        )

        child = mg.kml_geometries[0]
        assert child.extrude is True  # ty: ignore[missing-union-attribute]
        assert child.tessellate is True  # ty: ignore[missing-union-attribute]
        assert child.altitude_mode == AltitudeMode.absolute  # ty: ignore[missing-union-attribute]


class TestMultiPolygonStdLibrary(StdLibrary):
    def test_1_polygon(self) -> None:
        """Test with one polygon."""
        p = geo.MultiPolygon(
            [(((1, 2), (3, 4), (5, 6), (1, 2)),)],
        )

        mg = MultiGeometry(ns="", geometry=p)

        assert (
            "coordinates>1.000000,2.000000 3.000000,4.000000 5.000000,6.000000 "
            "1.000000,2.000000</" in mg.to_string(precision=6)
        )
        assert "MultiGeometry>" in mg.to_string()
        assert "Polygon>" in mg.to_string()
        assert "outerBoundaryIs>" in mg.to_string()
        assert "innerBoundaryIs>" not in mg.to_string()

    def test_1_polygons_with_holes(self) -> None:
        """Test with one polygon with holes."""
        p = geo.MultiPolygon(
            [
                (
                    ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)),
                    [((0.25, 0.25), (0.25, 0.5), (0.5, 0.5), (0.5, 0.25))],
                ),
            ],
        )
        mg = MultiGeometry(geometry=p)

        assert (
            "coordinates>0.000000,0.000000 0.000000,1.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000</" in mg.to_string(precision=6)
        )
        assert (
            "coordinates>0.250000,0.250000 0.250000,0.500000 0.500000,0.500000 "
            "0.500000,0.250000 0.250000,0.250000</" in mg.to_string(precision=6)
        )
        assert "MultiGeometry>" in mg.to_string()
        assert "Polygon>" in mg.to_string()
        assert "outerBoundaryIs>" in mg.to_string()
        assert "innerBoundaryIs>" in mg.to_string()

    def test_2_polygons(self) -> None:
        """Test with two polygons."""
        p = geo.MultiPolygon(
            [
                (
                    ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)),
                    [((0.1, 0.1), (0.1, 0.2), (0.2, 0.2), (0.2, 0.1))],
                ),
                (((0.0, 0.0), (0.0, 2.0), (1.0, 1.0), (1.0, 0.0)),),
            ],
        )

        mg = MultiGeometry(geometry=p)

        assert (
            "coordinates>0.000000,0.000000 0.000000,1.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000</" in mg.to_string(precision=6)
        )
        assert (
            "coordinates>0.100000,0.100000 0.100000,0.200000 0.200000,0.200000 "
            "0.200000,0.100000 0.100000,0.100000</" in mg.to_string(precision=6)
        )
        assert (
            "coordinates>0.000000,0.000000 0.000000,2.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000</" in mg.to_string(precision=6)
        )
        assert "MultiGeometry>" in mg.to_string()
        assert "Polygon>" in mg.to_string()
        assert "outerBoundaryIs>" in mg.to_string()
        assert "innerBoundaryIs>" in mg.to_string()

    def test_2_polygons_read(self) -> None:
        xml = (
            '<MultiGeometry xmlns="http://www.opengis.net/kml/2.2">'
            "<extrude>0</extrude><tessellate>0</tessellate>"
            "<Polygon><outerBoundaryIs><LinearRing>"
            "<coordinates>0.000000,0.000000 0.000000,1.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000</coordinates>"
            "</LinearRing></outerBoundaryIs>"
            "<innerBoundaryIs><LinearRing>"
            "<coordinates>0.100000,0.100000 0.100000,0.200000 0.200000,0.200000 "
            "0.200000,0.100000 0.100000,0.100000</coordinates>"
            "</LinearRing></innerBoundaryIs></Polygon>"
            "<Polygon><outerBoundaryIs><LinearRing>"
            "<coordinates>0.000000,0.000000 0.000000,2.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000</coordinates>"
            "</LinearRing></outerBoundaryIs></Polygon></MultiGeometry>"
        )

        mg = MultiGeometry.from_string(xml)

        assert mg.geometry == geo.MultiPolygon(
            [
                (
                    ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)),
                    [((0.1, 0.1), (0.1, 0.2), (0.2, 0.2), (0.2, 0.1))],
                ),
                (((0.0, 0.0), (0.0, 2.0), (1.0, 1.0), (1.0, 0.0)),),
            ],
        )


class TestGeometryCollectionStdLibrary(StdLibrary):
    """Test heterogeneous geometry collections."""

    def test_1_point(self) -> None:
        """Test with one point."""
        p = geo.GeometryCollection([geo.Point(1, 2)])

        mg = MultiGeometry(geometry=p)

        assert "coordinates>1.000000,2.000000</" in mg.to_string(precision=6)
        assert "MultiGeometry>" in mg.to_string()
        assert "Point>" in mg.to_string()

    def test_geometries(self) -> None:
        p = geo.Point(1, 2)
        ls = geo.LineString(((1, 2), (2, 0)))
        lr = geo.LinearRing(((0, 0), (0, 1), (1, 1), (1, 0), (0, 0)))
        poly = geo.Polygon(
            [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)],
            [[(0.1, 0.1), (0.1, 0.9), (0.9, 0.9), (0.9, 0.1), (0.1, 0.1)]],
        )
        gc = geo.GeometryCollection([p, ls, lr, poly])

        mg = MultiGeometry(geometry=gc)

        assert "Point>" in mg.to_string()
        assert "LineString>" in mg.to_string()
        assert "LinearRing>" in mg.to_string()
        assert "Polygon>" in mg.to_string()
        assert "MultiGeometry>" in mg.to_string()

    def test_multi_geometries(self) -> None:
        p = geo.Point(1, 2)
        ls = geo.LineString(((1, 2), (2, 0)))
        lr = geo.LinearRing(((0, 0), (0, 1), (1, 1), (1, 0), (0, 0)))
        poly = geo.Polygon(
            [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)],
            [[(0.1, 0.1), (0.1, 0.9), (0.9, 0.9), (0.9, 0.1), (0.1, 0.1)]],
        )
        gc = geo.GeometryCollection([p, ls, lr, poly])
        mp = geo.MultiPolygon(
            [
                (
                    ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)),
                    [((0.1, 0.1), (0.1, 0.2), (0.2, 0.2), (0.2, 0.1))],
                ),
                (((0.0, 0.0), (0.0, 2.0), (1.0, 1.0), (1.0, 0.0)),),
            ],
        )
        ml = geo.MultiLineString([[(1, 2), (3, 4)], [(5, 6), (7, 8)]])
        mgc = geo.GeometryCollection([gc, mp, ml])
        mg = MultiGeometry(ns="", geometry=mgc)

        assert "Point>" in mg.to_string()
        assert "LineString>" in mg.to_string()
        assert "LinearRing>" in mg.to_string()
        assert "Polygon>" in mg.to_string()
        assert "MultiGeometry>" in mg.to_string()

    def test_multi_geometries_verbose(self) -> None:
        p = geo.Point(1, 2)
        ls = geo.LineString(((1, 2), (2, 0)))
        lr = geo.LinearRing(((0, 0), (0, 1), (1, 1), (1, 0), (0, 0)))
        poly = geo.Polygon(
            [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)],
            [[(0.1, 0.1), (0.1, 0.9), (0.9, 0.9), (0.9, 0.1), (0.1, 0.1)]],
        )
        gc = geo.GeometryCollection([p, ls, lr, poly])
        mp = geo.MultiPolygon(
            [
                (
                    ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)),
                    [((0.1, 0.1), (0.1, 0.2), (0.2, 0.2), (0.2, 0.1))],
                ),
                (((0.0, 0.0), (0.0, 2.0), (1.0, 1.0), (1.0, 0.0)),),
            ],
        )
        ml = geo.MultiLineString([[(1, 2), (3, 4)], [(5, 6), (7, 8)]])
        mgc = geo.GeometryCollection([gc, mp, ml])
        mg = MultiGeometry(ns="", geometry=mgc)

        xml = mg.to_string(verbosity=Verbosity.verbose)
        assert xml.count("tessellate>0<") == 12  # points do not have tessellate
        assert xml.count("extrude>0<") == 13
        assert xml.count("altitudeMode") == 26
        assert xml.count(">clampToGround<") == 13

    def test_geometry_error(self) -> None:
        """Test GeometryError."""
        p = geo.MultiPoint(((1.0, 2.0),))

        with pytest.raises(GeometryError):
            MultiGeometry(geometry=p, kml_geometries=(MultiGeometry(geometry=p),))

    def test_multi_geometries_read(self) -> None:
        xml = (
            '<MultiGeometry xmlns="http://www.opengis.net/kml/2.2">'
            "<extrude>0</extrude><tessellate>0</tessellate>"
            "<MultiGeometry><Point><coordinates>1.000000,2.000000</coordinates></Point>"
            "<LineString><coordinates>1.000000,2.000000 2.000000,0.000000</coordinates>"
            "</LineString><LinearRing><coordinates>0.000000,0.000000 0.000000,1.000000 "
            "1.000000,1.000000 1.000000,0.000000 0.000000,0.000000</coordinates>"
            "</LinearRing><Polygon><outerBoundaryIs><LinearRing>"
            "<coordinates>0.000000,0.000000 0.000000,1.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000</coordinates></LinearRing>"
            "</outerBoundaryIs><innerBoundaryIs><LinearRing>"
            "<coordinates>0.100000,0.100000 0.100000,0.900000 0.900000,0.900000 "
            "0.900000,0.100000 0.100000,0.100000</coordinates></LinearRing>"
            "</innerBoundaryIs></Polygon></MultiGeometry>"
            "<MultiGeometry><Polygon><outerBoundaryIs><LinearRing>"
            "<coordinates>0.000000,0.000000 0.000000,1.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000</coordinates></LinearRing>"
            "</outerBoundaryIs><innerBoundaryIs><LinearRing>"
            "<coordinates>0.100000,0.100000 0.100000,0.200000 0.200000,0.200000 "
            "0.200000,0.100000 0.100000,0.100000</coordinates></LinearRing>"
            "</innerBoundaryIs></Polygon>"
            "<Polygon><outerBoundaryIs><LinearRing>"
            "<coordinates>0.000000,0.000000 0.000000,2.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000</coordinates></LinearRing>"
            "</outerBoundaryIs></Polygon></MultiGeometry><MultiGeometry><LineString>"
            "<coordinates>1.000000,2.000000 3.000000,4.000000</coordinates>"
            "</LineString><LineString><coordinates>5.000000,6.000000 7.000000,8.000000"
            "</coordinates></LineString></MultiGeometry></MultiGeometry>"
        )

        mg = MultiGeometry.from_string(xml)

        assert mg.geometry == geo.GeometryCollection(
            (
                geo.GeometryCollection(
                    (
                        geo.Point(1.0, 2.0),
                        geo.LineString(((1.0, 2.0), (2.0, 0.0))),
                        geo.Polygon(
                            (
                                (0.0, 0.0),
                                (0.0, 1.0),
                                (1.0, 1.0),
                                (1.0, 0.0),
                                (0.0, 0.0),
                            ),
                            (
                                (
                                    (0.1, 0.1),
                                    (0.1, 0.9),
                                    (0.9, 0.9),
                                    (0.9, 0.1),
                                    (0.1, 0.1),
                                ),
                            ),
                        ),
                        geo.LinearRing(
                            (
                                (0.0, 0.0),
                                (0.0, 1.0),
                                (1.0, 1.0),
                                (1.0, 0.0),
                                (0.0, 0.0),
                            ),
                        ),
                    ),
                ),
                geo.MultiPolygon(
                    (
                        (
                            (
                                (0.0, 0.0),
                                (0.0, 1.0),
                                (1.0, 1.0),
                                (1.0, 0.0),
                                (0.0, 0.0),
                            ),
                            (
                                (
                                    (0.1, 0.1),
                                    (0.1, 0.2),
                                    (0.2, 0.2),
                                    (0.2, 0.1),
                                    (0.1, 0.1),
                                ),
                            ),
                        ),
                        (((0.0, 0.0), (0.0, 2.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)),),
                    ),
                ),
                geo.MultiLineString(
                    (((1.0, 2.0), (3.0, 4.0)), ((5.0, 6.0), (7.0, 8.0))),
                ),
            ),
        )

    def test_empty_multi_geometries_read(self) -> None:
        xml = (
            '<MultiGeometry xmlns="http://www.opengis.net/kml/2.2">'
            "<extrude>0</extrude><tessellate>0</tessellate>"
            "<MultiGeometry></MultiGeometry></MultiGeometry>"
        )

        mg = MultiGeometry.from_string(xml)

        assert mg.geometry is None
        assert "MultiGeometry" in mg.to_string()
        assert "coordinates" not in mg.to_string()
        assert not hasattr(mg, "extrude")
        assert not hasattr(mg, "tessellate")


class TestMultiGeometryAttributesStdLibrary(StdLibrary):
    """Test the attributes of the MultiGeometry itself."""

    def test_explicit_namespace_is_kept(self) -> None:
        """
        A MultiGeometry is written in the namespace the caller or document gives.

        Otherwise the KML output has the wrong element namespace.
        """
        mg = MultiGeometry(ns="")

        assert mg.ns == ""

    def test_custom_name_spaces_are_kept(self) -> None:
        """The document's namespace mapping is kept so extension namespaces resolve."""
        mg = MultiGeometry(name_spaces={"ex": "{http://example.com/}"})

        assert mg.name_spaces["ex"] == "{http://example.com/}"

    def test_target_id_is_kept(self) -> None:
        """Without its targetId a KML Update no longer targets the MultiGeometry."""
        mg = MultiGeometry(target_id="target-1")

        assert mg.target_id == "target-1"

    def test_additional_keyword_arguments_are_kept(self) -> None:
        """Extra (user-registered extension) attributes are not silently discarded."""
        mg = MultiGeometry(custom="value")

        assert mg.custom == "value"

    def test_read_name_spaces_apply_to_child_geometries(self) -> None:
        """
        A caller's namespace mapping carries over to the parsed child geometries.

        Otherwise map authors lose their custom namespaces on those children.
        """
        xml = (
            '<kml:MultiGeometry xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:Point><kml:coordinates>1.000000,2.000000</kml:coordinates>"
            "</kml:Point></kml:MultiGeometry>"
        )

        mg = MultiGeometry.from_string(xml, name_spaces={"ex": "{http://example.com/}"})

        assert mg.kml_geometries[0].name_spaces["ex"] == "{http://example.com/}"


class TestMultiPointLxml(Lxml, TestMultiPointStdLibrary):
    """Test with lxml."""


class TestMultiPointPyuppsala(Pyuppsala, TestMultiPointStdLibrary):
    """Test with pyuppsala."""


class TestMultiLineStringLxml(Lxml, TestMultiLineStringStdLibrary):
    """Test with lxml."""


class TestMultiLineStringPyuppsala(Pyuppsala, TestMultiLineStringStdLibrary):
    """Test with pyuppsala."""


class TestMultiPolygonLxml(Lxml, TestMultiPolygonStdLibrary):
    """Test with lxml."""


class TestMultiPolygonPyuppsala(Pyuppsala, TestMultiPolygonStdLibrary):
    """Test with pyuppsala."""


class TestGeometryCollectionLxml(Lxml, TestGeometryCollectionStdLibrary):
    """Test with lxml."""


class TestGeometryCollectionPyuppsala(Pyuppsala, TestGeometryCollectionStdLibrary):
    """Test with pyuppsala."""


class TestMultiGeometryAttributesLxml(Lxml, TestMultiGeometryAttributesStdLibrary):
    """Test with lxml."""


class TestMultiGeometryAttributesPyuppsala(
    Pyuppsala,
    TestMultiGeometryAttributesStdLibrary,
):
    """Test with pyuppsala."""


class TestMultiPointLeptris(Leptris, TestMultiPointStdLibrary):
    """Test with leptris."""


class TestMultiLineStringLeptris(Leptris, TestMultiLineStringStdLibrary):
    """Test with leptris."""


class TestMultiPolygonLeptris(Leptris, TestMultiPolygonStdLibrary):
    """Test with leptris."""


class TestGeometryCollectionLeptris(Leptris, TestGeometryCollectionStdLibrary):
    """Test with leptris."""


class TestMultiGeometryAttributesLeptris(
    Leptris,
    TestMultiGeometryAttributesStdLibrary,
):
    """Test with leptris."""
