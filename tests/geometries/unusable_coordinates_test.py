# Copyright (C) 2026  Christian Ledermann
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

"""Test coordinates which cannot, or can only partly, form a geometry (#618)."""

from typing import TYPE_CHECKING
from typing import cast

import pytest

import fastkml
from fastkml.exceptions import KMLParseError
from fastkml.exceptions import KMLWriteError
from fastkml.features import Placemark
from fastkml.geometry import Coordinates
from fastkml.geometry import InnerBoundaryIs
from fastkml.geometry import LinearRing
from fastkml.geometry import LineString
from fastkml.geometry import MultiGeometry
from fastkml.geometry import OuterBoundaryIs
from fastkml.geometry import Point
from fastkml.geometry import Polygon
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary

if TYPE_CHECKING:
    from pygeoif.types import LineType

GOOD = "0,0 0,9 9,9 0,0"
UNUSABLE = ("1", "1 2", "1,2,3,4", "1,2 3,4,5", "1,inf 2,2")
SHORT_RINGS = ("1,1", "0,0 1,1", "0,0 1,1 0,0")


def _xml(tag: str, coordinates: str) -> str:
    return (
        f'<{tag} xmlns="http://www.opengis.net/kml/2.2">'
        f"<coordinates>{coordinates}</coordinates></{tag}>"
    )


def _polygon(outer: str, inner: str) -> str:
    ring = "<LinearRing><coordinates>{}</coordinates></LinearRing>"
    return (
        '<Polygon xmlns="http://www.opengis.net/kml/2.2">'
        f"<outerBoundaryIs>{ring.format(outer)}</outerBoundaryIs>"
        f"<innerBoundaryIs>{ring.format(inner)}</innerBoundaryIs>"
        "</Polygon>"
    )


def _coords(*coords: tuple[float, ...]) -> Coordinates:
    return Coordinates(coords=cast("LineType", list(coords)))


class TestUnusableCoordinates(StdLibrary):
    @pytest.mark.parametrize("cls", [Point, LineString, LinearRing])
    @pytest.mark.parametrize("coordinates", UNUSABLE)
    def test_strict(
        self,
        cls: type[Point] | type[LineString],
        coordinates: str,
    ) -> None:
        with pytest.raises(KMLParseError):
            cls.from_string(_xml(cls.get_tag_name(), coordinates))

    @pytest.mark.parametrize("cls", [Point, LineString, LinearRing])
    @pytest.mark.parametrize("coordinates", UNUSABLE)
    def test_lenient(
        self,
        cls: type[Point] | type[LineString],
        coordinates: str,
    ) -> None:
        geometry = cls.from_string(
            _xml(cls.get_tag_name(), coordinates),
            strict=False,
        )

        assert geometry.geometry is None
        assert "coordinates" not in geometry.to_string()

    def test_nan_is_accepted(self) -> None:
        """A point with NaN is left out of the geometry, but is written back."""
        line = LineString.from_string(_xml("LineString", "0,0 nan,nan 2,2"))

        assert line.geometry is not None
        assert len(line.geometry.coords) == 2
        assert LineString.from_string(line.to_string()).to_string() == line.to_string()
        assert "nan" in Placemark(kml_geometry=line).to_string()

    @pytest.mark.parametrize(
        ("cls", "coordinates"),
        [
            (LineString, "nan,1 2,2"),
            (LineString, "nan,nan"),
            (LinearRing, "0,0 1,1 nan,nan 0,0"),
            (LinearRing, "nan,nan"),
        ],
    )
    def test_nan_does_not_count_as_a_point(
        self,
        cls: type[LineString],
        coordinates: str,
    ) -> None:
        xml = _xml(cls.get_tag_name(), coordinates)

        with pytest.raises(KMLParseError):
            cls.from_string(xml)
        assert "nan" in cls.from_string(xml, strict=False).to_string()

    @pytest.mark.parametrize("cls", [Point, LineString, LinearRing])
    def test_nan_only_child(self, cls: type[Point] | type[LineString]) -> None:
        child = cls.from_string(_xml(cls.get_tag_name(), "nan,nan"), strict=False)
        child.id = "pending"
        for parent in (
            Placemark(kml_geometry=child),
            MultiGeometry(kml_geometries=[child]),
        ):
            xml = parent.to_string()
            assert 'id="pending"' in xml
            assert "coordinates" not in xml
            assert type(parent).from_string(xml).to_string() == xml

        # Writing the parent leaves the original coordinates on the child.
        assert "nan" in child.to_string()

    @pytest.mark.parametrize(
        ("cls", "coordinates"),
        [
            (LineString, "1,1 1,1"),
            (LinearRing, "0,0 0,0 1,1"),
            (LinearRing, "0,0 0,0 1,1 0,0"),
        ],
    )
    def test_repeated_points_count_once(
        self,
        cls: type[LineString],
        coordinates: str,
    ) -> None:
        xml = _xml(cls.get_tag_name(), coordinates)

        with pytest.raises(KMLParseError):
            cls.from_string(xml)
        assert cls.from_string(xml, strict=False).geometry is not None

    def test_points_differing_in_altitude_are_not_repeated(self) -> None:
        line = LineString.from_string(_xml("LineString", "1,1,0 1,1,5"))

        assert line.geometry is not None
        assert len(line.geometry.coords) == 2

    def test_constructed_mixed_dimensions_raise_on_write(self) -> None:
        line = LineString(kml_coordinates=_coords((1.0, 2.0), (3.0, 4.0, 5.0)))

        with pytest.raises(KMLWriteError):
            line.to_string()

    def test_point_with_several_tuples(self) -> None:
        xml = _xml("Point", "1,1 2,2")

        with pytest.raises(KMLParseError):
            Point.from_string(xml)
        assert Point.from_string(xml, strict=False).geometry is None

    @pytest.mark.parametrize("coordinates", SHORT_RINGS)
    def test_short_ring(self, coordinates: str) -> None:
        xml = _xml("LinearRing", coordinates)

        with pytest.raises(KMLParseError):
            LinearRing.from_string(xml)
        ring = LinearRing.from_string(xml, strict=False)
        assert ring.geometry is not None
        assert LinearRing.from_string(ring.to_string(), strict=False) == ring

    @pytest.mark.parametrize("coordinates", SHORT_RINGS)
    def test_short_polygon_boundaries(self, coordinates: str) -> None:
        for xml in (_polygon(coordinates, GOOD), _polygon(GOOD, coordinates)):
            with pytest.raises(KMLParseError):
                Polygon.from_string(xml)

    def test_unclosed_triangle(self) -> None:
        ring = LinearRing.from_string(_xml("LinearRing", "0,0 1,1 1,0"))

        assert ring.geometry is not None

    def test_one_point_line_string(self) -> None:
        xml = _xml("LineString", "1,1")

        with pytest.raises(KMLParseError):
            LineString.from_string(xml)
        assert LineString.from_string(xml, strict=False).geometry is not None

    @pytest.mark.parametrize("cls", [Point, LineString, LinearRing])
    def test_empty_is_accepted(self, cls: type[Point] | type[LineString]) -> None:
        geometry = cls.from_string(_xml(cls.get_tag_name(), ""))

        assert geometry.geometry is None
        assert geometry == cls.from_string(_xml(cls.get_tag_name(), ""))

    @pytest.mark.parametrize("outer", ["1 2", "nan,nan"])
    def test_polygon_without_outer_ring_writes_no_inner_rings(self, outer: str) -> None:
        polygon = Polygon.from_string(_polygon(outer, GOOD), strict=False)

        xml = polygon.to_string()
        assert "outerBoundaryIs" in xml
        assert "innerBoundaryIs" not in xml
        assert "coordinates" not in xml
        assert Polygon.from_string(xml).to_string() == xml
        assert polygon.inner_boundaries

    @pytest.mark.parametrize("inner", ["", "1 2", "nan,nan"])
    def test_empty_inner_ring_with_an_outer_ring(self, inner: str) -> None:
        polygon = Polygon.from_string(_polygon(GOOD, inner), strict=inner == "")

        again = Polygon.from_string(polygon.to_string())

        assert len(again.inner_boundaries) == 1
        assert again.inner_boundaries[0].kml_geometry is not None
        assert again.inner_boundaries[0].geometry is None
        assert again.geometry == polygon.geometry

    @pytest.mark.parametrize("cls", [Point, LineString, LinearRing])
    def test_unusable_is_never_equal(self, cls: type[Point] | type[LineString]) -> None:
        geometry = cls(kml_coordinates=_coords((1.0,), (2.0,)))
        other = cls(kml_coordinates=_coords((5.0,), (6.0,)))

        assert geometry != other
        assert geometry != geometry  # noqa: PLR0124
        assert geometry != cls()
        assert cls() != geometry

    def test_unusable_polygon_is_never_equal(self) -> None:
        polygon = Polygon(
            outer_boundary=OuterBoundaryIs(
                kml_geometry=LinearRing(kml_coordinates=_coords((1.0,), (2.0,))),
            ),
        )

        assert polygon != polygon  # noqa: PLR0124
        assert polygon != Polygon()
        assert Polygon() == Polygon()

    @pytest.mark.parametrize("cls", [LineString, LinearRing])
    def test_repr_keeps_coordinates(self, cls: type[LineString]) -> None:
        line = cls(kml_coordinates=_coords((1.0,), (2.0,)))

        evaluated = eval(repr(line), {"fastkml": fastkml})  # noqa: S307

        assert evaluated.kml_coordinates.coords == [(1.0,), (2.0,)]

    def test_polygon_repr_keeps_coordinates(self) -> None:
        polygon = Polygon(
            outer_boundary=OuterBoundaryIs(
                kml_geometry=LinearRing(kml_coordinates=_coords((1.0,), (2.0,))),
            ),
            inner_boundaries=[
                InnerBoundaryIs(
                    kml_geometry=LinearRing(kml_coordinates=_coords((3.0,))),
                ),
            ],
        )

        evaluated = eval(repr(polygon), {"fastkml": fastkml})  # noqa: S307

        assert repr(evaluated) == repr(polygon)
        assert "(3.0,)" in repr(evaluated)

    def test_constructed_line_still_raises_on_write(self) -> None:
        line = LineString(kml_coordinates=_coords((1.0,), (2.0,)))

        with pytest.raises(KMLWriteError):
            line.to_string()
        assert "LineString" not in Placemark(kml_geometry=line).to_string()


class TestUnusableCoordinatesLxml(Lxml, TestUnusableCoordinates):
    """Test with lxml."""


class TestUnusableCoordinatesPyuppsala(Pyuppsala, TestUnusableCoordinates):
    """Test with pyuppsala."""
