# Copyright (C) 2024 Rishit Chaudhary, Christian Ledermann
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
"""Test the geometry error handling."""

from collections.abc import Callable
from unittest.mock import Mock
from unittest.mock import patch

import pytest

from fastkml.enums import Verbosity
from fastkml.exceptions import KMLParseError
from fastkml.exceptions import KMLWriteError
from fastkml.geometry import _unknown_geometry_type
from fastkml.geometry import coordinates_subelement
from fastkml.geometry import handle_invalid_geometry_error
from tests.base import StdLibrary


class TestGeometryFunctions(StdLibrary):
    """Test functions in Geometry."""

    @patch("fastkml.config.etree.tostring", return_value=b"<kml:../>")
    def test_handle_invalid_geometry_error_true(
        self,
        mock_to_string: Callable[..., str],
    ) -> None:
        mock_element = Mock()
        with pytest.raises(
            KMLParseError,
            match=mock_to_string.return_value.decode(),  # type: ignore[attr-defined]
        ):
            handle_invalid_geometry_error(
                error=ValueError(),
                element=mock_element,
                strict=True,
            )
        mock_to_string.assert_called_once_with(  # type: ignore[attr-defined]
            mock_element,
            encoding="UTF-8",
        )

    @patch("fastkml.config.etree.tostring", return_value=b"<kml:... />")
    def test_handle_invalid_geometry_error_false(
        self,
        mock_to_string: Callable[..., str],
    ) -> None:
        mock_element = Mock()
        handle_invalid_geometry_error(
            error=ValueError(),
            element=mock_element,
            strict=False,
        )
        mock_to_string.assert_called_once_with(  # type: ignore[attr-defined]
            mock_element,
            encoding="UTF-8",
        )

    def test_coordinates_subelement_exception(self) -> None:
        obj = Mock()
        obj.coordinates = [(1.123456, 2.654321, 3.111111, 4.222222)]

        element = Mock()

        precision = 9
        attr_name = "coordinates"

        with pytest.raises(KMLWriteError):
            coordinates_subelement(
                obj=obj,
                attr_name=attr_name,
                node_name="",
                element=element,
                precision=precision,
                verbosity=Verbosity.terse,
                default=None,
            )

    def test_coordinates_subelement_error_names_coordinates(self) -> None:
        """
        Coordinates subelement error names coordinates.

        A user whose geometry cannot be written to KML is told that the coordinate
        dimensions are invalid and which coordinates caused it, so they can fix them.
        """
        obj = Mock()
        obj.coordinates = [(1.0, 2.0, 3.0, 4.0)]

        with pytest.raises(
            KMLWriteError,
            match=r"^Invalid dimensions in coordinates '\[\(1.0, 2.0, 3.0, 4.0\)\]'$",
        ):
            coordinates_subelement(
                obj=obj,
                attr_name="coordinates",
                node_name="",
                element=Mock(),
                precision=None,
                verbosity=Verbosity.terse,
                default=None,
            )

    def test_unknown_geometry_type_names_the_type(self) -> None:
        """No business rule could be found for this behaviour."""
        with pytest.raises(
            KMLWriteError,
            match="Unsupported geometry type <class 'object'>",
        ):
            _unknown_geometry_type(object())  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    def test_coordinates_subelement_missing_attribute(self) -> None:
        """No business rule could be found for this behaviour."""
        element = Mock()
        element.text = None

        coordinates_subelement(
            obj=Mock(spec=[]),
            attr_name="coords",
            node_name="",
            element=element,
            precision=None,
            verbosity=Verbosity.normal,
            default=None,
        )

        assert element.text is None
