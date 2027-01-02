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
"""Test that characters which XML does not allow are rejected when writing."""

import pytest

import fastkml
from fastkml.data import Data
from fastkml.data import ExtendedData
from fastkml.exceptions import KMLWriteError
from fastkml.gx.data import SimpleArrayData
from fastkml.types import CDATA
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary

NOT_ALLOWED = ("\x00", "\x01", "\x0b", "\x1f", "\ud800", "\ufffe", "\uffff")


class TestXmlCharacters(StdLibrary):
    @pytest.mark.parametrize("character", NOT_ALLOWED)
    def test_text_is_rejected(self, character: str) -> None:
        placemark = fastkml.Placemark(name=f"a{character}b")

        with pytest.raises(
            KMLWriteError,
            match=rf"^Placemark\.name holds U\+{ord(character):04X}, ",
        ):
            placemark.to_string()

    def test_attribute_is_rejected(self) -> None:
        with pytest.raises(KMLWriteError, match=r"^Placemark\.id holds U\+0001"):
            fastkml.Placemark(id="\x01").to_string()

    def test_cdata_is_rejected(self) -> None:
        placemark = fastkml.Placemark(description=CDATA("<b>\x01</b>"))

        with pytest.raises(KMLWriteError, match=r"^Placemark\.description holds"):
            placemark.to_string()

    def test_nested_value_is_rejected(self) -> None:
        data = ExtendedData(elements=[Data(name="key", value="\x01")])
        kml = fastkml.KML(features=[fastkml.Placemark(extended_data=data)])

        with pytest.raises(KMLWriteError, match=r"^Data\.value holds U\+0001"):
            kml.to_string()

    def test_value_in_a_list_is_rejected(self) -> None:
        array = SimpleArrayData(name="heartrate", data=["1", "\x01"])

        with pytest.raises(KMLWriteError, match=r"^SimpleArrayData\.data holds"):
            array.to_string()

    def test_value_in_an_assigned_tuple_is_rejected(self) -> None:
        array = SimpleArrayData(name="heartrate", data=["1"])
        array.data = ("1", "\x01")  # type: ignore[assignment]

        with pytest.raises(KMLWriteError, match=r"^SimpleArrayData\.data holds"):
            array.to_string()

    def test_value_set_after_construction_is_rejected(self) -> None:
        placemark = fastkml.Placemark(name="valid")
        placemark.name = "\x01"

        with pytest.raises(KMLWriteError):
            placemark.to_string()

    def test_allowed_characters_are_read_back(self) -> None:
        name = "a\tb\nc \ud7ff\ue000\ufffd\U00010000\U0010ffff"
        placemark = fastkml.Placemark(name=name)

        parsed = fastkml.Placemark.from_string(placemark.to_string())

        assert parsed.name == name


class TestXmlCharactersLxml(Lxml, TestXmlCharacters):
    """Test with lxml."""


class TestXmlCharactersPyuppsala(Pyuppsala, TestXmlCharacters):
    """Test with pyuppsala."""


class TestXmlCharactersLeptris(Leptris, TestXmlCharacters):
    """Test with leptris."""
