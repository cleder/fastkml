# Copyright (C) 2023 Christian Ledermann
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
from fastkml.geometry import OuterBoundaryIs
from fastkml.geometry import Polygon
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_equal(self) -> None:
        """Test equality."""
        poly = geo.Polygon([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])

        polygon1 = Polygon(ns="", geometry=poly)
        polygon2 = Polygon(ns="", geometry=poly)

        assert polygon1 == polygon2

    @pytest.mark.parametrize("boundary", ["outer", "inner"])
    @pytest.mark.parametrize(
        ("attribute", "default", "different"),
        [
            ("altitude_mode", AltitudeMode.clamp_to_ground, AltitudeMode.absolute),
            ("extrude", False, True),
            ("tessellate", False, True),
        ],
    )
    def test_equality_respects_ring_rendering_options(
        self,
        boundary: str,
        attribute: str,
        default: bool | AltitudeMode,
        different: bool | AltitudeMode,
    ) -> None:
        """Equal coordinates do not make differently rendered rings equal."""
        poly = geo.Polygon(
            [(0, 0), (0, 2), (2, 2), (2, 0), (0, 0)],
            [[(0.5, 0.5), (1.5, 0.5), (1.5, 1.5), (0.5, 1.5), (0.5, 0.5)]],
        )
        first = Polygon(geometry=poly)
        second = Polygon(geometry=poly)
        selected = (
            second.outer_boundary if boundary == "outer" else second.inner_boundaries[0]
        )

        assert selected is not None
        ring = selected.kml_geometry
        assert ring is not None
        setattr(ring, attribute, default)

        assert first == second
        assert second == first

        setattr(ring, attribute, different)

        assert first.geometry == second.geometry
        assert first != second
        assert second != first

    def test_not_equal(self) -> None:
        """Test inequality."""
        polygon = Polygon(ns="")
        boundary = OuterBoundaryIs(ns="")

        assert polygon != boundary

    def test_exterior_only(self) -> None:
        """Test exterior only."""
        poly = geo.Polygon([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])

        polygon = Polygon(ns="", geometry=poly)

        assert "outerBoundaryIs>" in polygon.to_string()
        assert "innerBoundaryIs>" not in polygon.to_string()
        assert "LinearRing>" in polygon.to_string()
        assert (
            "0.000000,0.000000 0.000000,1.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000"
        ) in polygon.to_string(precision=6)

    def test_exterior_interior(self) -> None:
        """Test exterior and interior."""
        poly = geo.Polygon(
            [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)],
            [[(0.1, 0.1), (0.1, 0.9), (0.9, 0.9), (0.9, 0.1), (0.1, 0.1)]],
        )

        polygon = Polygon(ns="", geometry=poly)

        assert "outerBoundaryIs>" in polygon.to_string()
        assert "innerBoundaryIs>" in polygon.to_string()
        assert "LinearRing>" in polygon.to_string()
        assert (
            "0.000000,0.000000 0.000000,1.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000"
        ) in polygon.to_string(precision=6)
        assert (
            "0.100000,0.100000 0.100000,0.900000 0.900000,0.900000 "
            "0.900000,0.100000 0.100000,0.100000"
        ) in polygon.to_string(precision=6)

    def test_exterior_interior_tessellate_extrude_altitude_mode(self) -> None:
        """
        Test exterior and interior with tessellate, extrude and altitude mode.

        This should be set on the Polygon level, not on the LinearRing level.
        """
        poly = geo.Polygon(
            [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)],
            [[(0.1, 0.1), (0.1, 0.9), (0.9, 0.9), (0.9, 0.1), (0.1, 0.1)]],
        )
        polygon = Polygon(
            ns="",
            geometry=poly,
            extrude=True,
            tessellate=True,
            altitude_mode=AltitudeMode.relative_to_ground,
        )

        xml = polygon.to_string()
        assert xml.count("extrude>1</") == 1
        assert xml.count("tessellate>1</") == 1
        assert xml.count("altitudeMode") == 2
        assert xml.count(">relativeToGround</") == 1

    def test_to_string_terse_default(self) -> None:
        """Test the to_string method, exclude default for extrude in terse mode."""
        poly = geo.Polygon([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])

        polygon = Polygon(ns="", geometry=poly, extrude=False)

        assert "extrude>0</" not in polygon.to_string(verbosity=Verbosity.terse)

    def test_to_string_terse_non_default(self) -> None:
        """Test the to_string method, include extrude when true in terse mode."""
        poly = geo.Polygon([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])

        polygon = Polygon(ns="", geometry=poly, extrude=True)

        assert "extrude>1</" in polygon.to_string(verbosity=Verbosity.terse)

    def test_to_string_verbose_default(self) -> None:
        """Test the to_string method, include default for extrude in verbose mode."""
        poly = geo.Polygon([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])

        polygon = Polygon(ns="", geometry=poly, extrude=False)

        assert "extrude>0</" in polygon.to_string(verbosity=Verbosity.verbose)

    def test_to_string_verbose_non_default(self) -> None:
        """Test the to_string method, include extrude when true in verbose mode."""
        poly = geo.Polygon([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])

        polygon = Polygon(ns="", geometry=poly, extrude=True)

        assert "extrude>1</" in polygon.to_string(verbosity=Verbosity.verbose)

    def test_to_string_verbose_none(self) -> None:
        """Test the to_string method, include extrude when true in verbose mode."""
        poly = geo.Polygon([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])

        polygon = Polygon(ns="", geometry=poly)

        assert "extrude>0</" in polygon.to_string(verbosity=Verbosity.verbose)

    def test_geometry_error(self) -> None:
        """Test GeometryError."""
        poly = geo.Polygon([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)])
        ob = OuterBoundaryIs(ns="")

        with pytest.raises(GeometryError):
            Polygon(geometry=poly, outer_boundary=ob)

    def test_from_string_exterior_only(self) -> None:
        """Test exterior only."""
        doc = """<kml:Polygon xmlns:kml="http://www.opengis.net/kml/2.2">
          <kml:outerBoundaryIs>
            <kml:LinearRing>
              <kml:coordinates>0.000000,0.000000 1.000000,0.000000 1.000000,1.000000
              0.000000,0.000000</kml:coordinates>
            </kml:LinearRing>
          </kml:outerBoundaryIs>
        </kml:Polygon>"""

        polygon2 = Polygon.from_string(doc)

        assert polygon2.geometry == geo.Polygon([(0, 0), (1, 0), (1, 1), (0, 0)])

    def test_from_string_interiors_only(self) -> None:
        """Test polygon without exterior."""
        doc = """<kml:Polygon xmlns:kml="http://www.opengis.net/kml/2.2">
          <kml:innerBoundaryIs>
            <kml:LinearRing>
              <kml:coordinates>0.000000,0.000000 1.000000,0.000000 1.000000,1.000000
              0.000000,0.000000</kml:coordinates>
            </kml:LinearRing>
          </kml:innerBoundaryIs>
        </kml:Polygon>"""

        assert not Polygon.from_string(doc)

    def test_from_string_exterior_wo_linearring(self) -> None:
        """Test exterior when no LinearRing in outer boundary."""
        doc = """<kml:Polygon xmlns:kml="http://www.opengis.net/kml/2.2">
          <kml:outerBoundaryIs>
            <kml:coordinates>0.000000,0.000000 1.000000,0.000000 1.000000,1.000000
            0.000000,0.000000</kml:coordinates>
          </kml:outerBoundaryIs>
          </kml:Polygon>"""

        assert not Polygon.from_string(doc)

    def test_from_string_interior_wo_linearring(self) -> None:
        """Test interior when no LinearRing in inner boundary."""
        doc = """<kml:Polygon xmlns:kml="http://www.opengis.net/kml/2.2">
        <kml:outerBoundaryIs>
            <kml:LinearRing>
              <kml:coordinates>0.000000,0.000000 1.000000,0.000000 1.000000,1.000000
              0.000000,0.000000</kml:coordinates>
            </kml:LinearRing>
          </kml:outerBoundaryIs>
        <kml:innerBoundaryIs>
        <kml:coordinates>0.000000,0.000000 1.000000,0.000000 1.000000,1.000000
        0.000000,0.000000</kml:coordinates>
        </kml:innerBoundaryIs>
        </kml:Polygon>"""

        poly = Polygon.from_string(doc)

        assert poly.geometry == geo.Polygon(
            ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 0.0)),
        )

    def test_from_string_exterior_interior(self) -> None:
        doc = """<kml:Polygon xmlns:kml="http://www.opengis.net/kml/2.2">
          <kml:outerBoundaryIs>
            <kml:LinearRing>
              <kml:coordinates>-1.000000,-1.000000 2.000000,-1.000000 2.000000,2.000000
              -1.000000,-1.000000</kml:coordinates>
            </kml:LinearRing>
          </kml:outerBoundaryIs>
          <kml:innerBoundaryIs>
            <kml:LinearRing>
              <kml:coordinates>0.000000,0.000000 1.000000,0.000000 1.000000,1.000000
              0.000000,0.000000</kml:coordinates>
            </kml:LinearRing>
          </kml:innerBoundaryIs>
        </kml:Polygon>
        """

        polygon = Polygon.from_string(doc)

        assert polygon.geometry == geo.Polygon(
            [(-1, -1), (2, -1), (2, 2), (-1, -1)],
            [[(0, 0), (1, 0), (1, 1), (0, 0)]],
        )

    def test_from_string_exterior_mixed_interior_relaxed(self) -> None:
        doc = """<kml:Polygon xmlns:kml="http://www.opengis.net/kml/2.2">
          <kml:outerBoundaryIs>
            <kml:LinearRing>
              <kml:coordinates>-1.000000,-1.000000 2.000000,-1.000000 2.000000,2.000000
              -1.000000,-1.000000</kml:coordinates>
            </kml:LinearRing>
          </kml:outerBoundaryIs>
          <kml:innerBoundaryIs>
            <kml:LinearRing>
              <kml:coordinates>0.000000,0.000000 1.000000,0.000000 1.000000,1.000000
              0.000000,0.000000,1.00000</kml:coordinates>
            </kml:LinearRing>
          </kml:innerBoundaryIs>
        </kml:Polygon>
        """

        polygon = Polygon.from_string(doc, strict=False)

        assert polygon.geometry == geo.Polygon(
            ((-1.0, -1.0), (2.0, -1.0), (2.0, 2.0), (-1.0, -1.0)),
        )

    def test_empty_polygon(self) -> None:
        """Test empty polygon."""
        doc = (
            '<Polygon xmlns="http://www.opengis.net/kml/2.2"><tessellate>1</tessellate>'
            "<outerBoundaryIs><LinearRing><coordinates/></LinearRing></outerBoundaryIs>"
            "</Polygon>"
        )

        polygon = Polygon.from_string(doc)

        assert not polygon.geometry
        assert polygon.outer_boundary is not None
        assert isinstance(polygon.outer_boundary, OuterBoundaryIs)
        assert len(polygon.inner_boundaries) == 0
        assert "tessellate>1</" in polygon.to_string()

    def test_init_keeps_explicit_namespace(self) -> None:
        """
        A caller's namespace is used as given.

        Otherwise the Polygon is written in another XML namespace than requested.
        """
        polygon = Polygon(ns="")

        assert polygon.ns == ""

    def test_init_keeps_custom_name_spaces(self) -> None:
        """
        A user's namespace prefixes stay on the Polygon.

        Otherwise lookups of their custom namespaces fail.
        """
        polygon = Polygon(name_spaces={"foo": "{http://example.com/foo}"})

        assert polygon.name_spaces["foo"] == "{http://example.com/foo}"

    def test_from_string_keeps_target_id(self) -> None:
        """
        A parsed Polygon keeps its targetId.

        Losing it breaks the user's reference to a loaded object, needed for Update.
        """
        doc = '<Polygon xmlns="http://www.opengis.net/kml/2.2" targetId="target-1"/>'

        polygon = Polygon.from_string(doc)

        assert polygon.target_id == "target-1"

    def test_init_keeps_additional_kwargs(self) -> None:
        """
        Additional attributes, e.g. from registered extensions, stay on the Polygon.

        Otherwise that data is silently lost.
        """
        polygon = Polygon(custom_attribute="value")

        assert polygon.custom_attribute == "value"


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""
