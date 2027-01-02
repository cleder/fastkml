# Copyright (C) 2023 - 2024 Christian Ledermann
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

"""Test the coordinates class."""

from fastkml.geometry import Coordinates
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestCoordinates(StdLibrary):
    def test_coordinates(self) -> None:
        """Test the init method."""
        coords = ((0, 0), (0, 1), (1, 1), (1, 0), (0, 0))

        coordinates = Coordinates(coords=coords)

        assert coordinates.to_string(precision=6).strip() == (
            '<kml:coordinates xmlns:kml="http://www.opengis.net/kml/2.2">'
            "0.000000,0.000000 0.000000,1.000000 1.000000,1.000000 "
            "1.000000,0.000000 0.000000,0.000000"
            "</kml:coordinates>"
        )

    def test_coordinates_from_string(self) -> None:
        """Test the from_string method."""
        coordinates = Coordinates.from_string(
            '<kml:coordinates xmlns:kml="http://www.opengis.net/kml/2.2">'
            "0.000000,0.000000 1.000000,0.000000 1.0,1.0 0.000000,0.000000"
            "</kml:coordinates>",
        )

        assert coordinates.coords == [(0, 0), (1, 0), (1, 1), (0, 0)]

    def test_coordinates_from_string_with_whitespace(self) -> None:
        """Test the from_string method with whitespace."""
        coordinates = Coordinates.from_string(
            '<kml:coordinates xmlns:kml="http://www.opengis.net/kml/2.2">\n'
            "-123.9404499372,49.169275246690,17 -123.940493701601,49.1694596207446,17 "
            "-123.940356261489,49.16947180231761,17 -123.940306243,49.169291706171,17 "
            "-123.940449937288,49.16927524669021,17   \n"
            "</kml:coordinates>",
        )

        assert coordinates.coords == [
            (-123.9404499372, 49.16927524669, 17.0),
            (-123.940493701601, 49.1694596207446, 17.0),
            (-123.940356261489, 49.16947180231761, 17.0),
            (-123.940306243, 49.169291706171, 17.0),
            (-123.940449937288, 49.16927524669021, 17.0),
        ]

    def test_coordinates_from_string_parse_error_relaxed(self) -> None:
        """Test the from_string method with a parse error."""
        coordinates = Coordinates.from_string(
            '<kml:coordinates xmlns:kml="http://www.opengis.net/kml/2.2">'
            "0.a,b.000000  1.0,1.0"
            "</kml:coordinates>",
            strict=False,
        )

        assert not coordinates.coords

    def test_coordinates_keeps_explicit_namespace(self) -> None:
        """
        A KML 2.1 document must keep coordinates in its namespace.

        Otherwise users get mixed-namespace output.
        """
        coordinates = Coordinates(ns="{http://earth.google.com/kml/2.1}")

        assert coordinates.ns == "{http://earth.google.com/kml/2.1}"

    def test_coordinates_uses_custom_name_spaces(self) -> None:
        """
        A user's own namespace mapping must govern how coordinates are written.

        Otherwise they are silently written in the default KML 2.2 namespace.
        """
        coordinates = Coordinates(
            name_spaces={"kml": "{http://earth.google.com/kml/2.1}"},
        )

        assert coordinates.name_spaces["kml"] == "{http://earth.google.com/kml/2.1}"
        assert coordinates.ns == "{http://earth.google.com/kml/2.1}"

    def test_coordinates_keeps_extra_keyword_arguments(self) -> None:
        """
        Extra keyword arguments are kept and shown in the repr.

        Otherwise callers lose data they attached to the object.
        """
        coordinates = Coordinates(custom="value")

        assert "'custom': 'value'" in repr(coordinates)


class TestCoordinatesLxml(Lxml, TestCoordinates):
    pass


class TestCoordinatesPyuppsala(Pyuppsala, TestCoordinates):
    pass


class TestCoordinatesLeptris(Leptris, TestCoordinates):
    """Test with leptris."""
