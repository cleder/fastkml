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

"""Test geometries whose coordinates do not have enough values."""

import pytest

from fastkml.geometry import LinearRing
from fastkml.geometry import LineString
from fastkml.geometry import Polygon
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary

GOOD = "0,0 0,9 9,9 0,0"
# one value per point, and points which have nothing in common
BAD = ("1", "1 2", "1,2 3")


def _ring(coordinates: str) -> str:
    return f"<LinearRing><coordinates>{coordinates}</coordinates></LinearRing>"


def _polygon(outer: str, inner: str) -> str:
    return (
        '<Polygon xmlns="http://www.opengis.net/kml/2.2">'
        f"<outerBoundaryIs>{_ring(outer)}</outerBoundaryIs>"
        f"<innerBoundaryIs>{_ring(inner)}</innerBoundaryIs>"
        "</Polygon>"
    )


class TestShortCoordinates(StdLibrary):
    @pytest.mark.parametrize("cls", [LineString, LinearRing])
    @pytest.mark.parametrize("coordinates", BAD)
    def test_line(
        self,
        cls: type[LineString],
        coordinates: str,
    ) -> None:
        line = cls.from_string(
            f'<{cls.get_tag_name()} xmlns="http://www.opengis.net/kml/2.2">'
            f"<coordinates>{coordinates}</coordinates>"
            f"</{cls.get_tag_name()}>",
        )

        assert line.geometry is None
        assert not line

    @pytest.mark.parametrize("coordinates", BAD)
    def test_polygon_outer_boundary(self, coordinates: str) -> None:
        polygon = Polygon.from_string(_polygon(coordinates, GOOD))

        assert polygon.geometry is None

    @pytest.mark.parametrize("coordinates", BAD)
    def test_polygon_inner_boundary(self, coordinates: str) -> None:
        polygon = Polygon.from_string(_polygon(GOOD, coordinates))

        assert polygon.geometry is not None
        assert not list(polygon.geometry.interiors)


class TestShortCoordinatesLxml(Lxml, TestShortCoordinates):
    """Test with lxml."""


class TestShortCoordinatesPyuppsala(Pyuppsala, TestShortCoordinates):
    """Test with pyuppsala."""
