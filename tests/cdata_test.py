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
"""Test writing text as CDATA sections."""

import fastkml
from fastkml import CDATA
from fastkml import Data
from fastkml import ExtendedData
from fastkml import Placemark
from fastkml import Snippet
from fastkml.styles import BalloonStyle
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary

HTML = "<b>fish & chips</b>"


class TestStdLibrary(StdLibrary):
    """The standard library has no CDATA support, so the text is escaped."""

    def test_description_is_a_string(self) -> None:
        placemark = Placemark(description=CDATA(f"  {HTML}  "))

        assert isinstance(placemark.description, CDATA)
        assert placemark.description == HTML

    def test_blank_is_none(self) -> None:
        assert Placemark(description=CDATA("  ")).description is None

    def test_description_is_escaped(self) -> None:
        serialized = Placemark(description=CDATA(HTML)).to_string()

        assert "&lt;b&gt;fish &amp; chips&lt;/b&gt;" in serialized
        assert "CDATA" not in serialized

    def test_repr_keeps_the_type(self) -> None:
        placemark = Placemark(description=CDATA(HTML))

        restored = eval(repr(placemark), {}, {"fastkml": fastkml})  # noqa: S307

        assert isinstance(restored.description, CDATA)
        assert restored == placemark


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml, which writes CDATA sections."""

    def test_description_is_escaped(self) -> None:
        serialized = Placemark(description=CDATA(HTML)).to_string()

        assert f"<![CDATA[{HTML}]]>" in serialized

    def test_plain_string_is_still_escaped(self) -> None:
        assert "CDATA" not in Placemark(description=HTML).to_string()

    def test_other_text_elements(self) -> None:
        marker = f"<![CDATA[{HTML}]]>"
        objects = (
            Placemark(name=CDATA(HTML)),
            Snippet(text=CDATA(HTML)),
            BalloonStyle(text=CDATA(HTML)),
            ExtendedData(elements=[Data(name="a", value=CDATA(HTML))]),
        )

        for obj in objects:
            assert marker in obj.to_string(), obj

    def test_cdata_end_marker_round_trips(self) -> None:
        text = "a ]]> b"

        serialized = Placemark(description=CDATA(text)).to_string()

        assert Placemark.from_string(serialized).description == text


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """pyuppsala has no CDATA support either, so the text is escaped."""


class TestLeptris(Leptris, TestStdLibrary):
    """Test with leptris."""
