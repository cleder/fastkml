# Copyright (C) 2026 Christian Ledermann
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

"""Test how typed attributes treat blank, padded and invalid values."""

import logging
from enum import Enum

import pytest

from fastkml import atom
from fastkml import config
from fastkml.enums import AltitudeMode
from fastkml.exceptions import KMLParseError
from fastkml.features import Snippet
from fastkml.helpers import attribute_enum_kwarg
from fastkml.helpers import attribute_float_kwarg
from fastkml.helpers import attribute_int_kwarg
from fastkml.helpers import subelement_enum_kwarg
from fastkml.helpers import subelement_float_kwarg
from fastkml.helpers import subelement_int_kwarg
from fastkml.registry import GetKWArgs
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary

TYPED_READERS: tuple[tuple[GetKWArgs, type[object]], ...] = (
    (attribute_int_kwarg, int),
    (attribute_float_kwarg, float),
    (attribute_enum_kwarg, AltitudeMode),
    (subelement_int_kwarg, int),
    (subelement_float_kwarg, float),
    (subelement_enum_kwarg, AltitudeMode),
)


def read(
    reader: GetKWArgs,
    cls: type[object],
    raw: str,
    *,
    strict: bool,
) -> dict[str, int | float | Enum]:
    """Read ``raw``, held by both an attribute and a subelement named ``b``."""
    element = config.etree.Element("a")
    element.set("b", raw)
    config.etree.SubElement(element, "b").text = raw
    return reader(
        element=element,
        ns="",
        name_spaces={},
        node_name="b",
        kwarg="c",
        classes=(cls,),
        strict=strict,
    )


class TestAttributeKinds(StdLibrary):
    def test_invalid_int_attribute_is_a_parse_error(self) -> None:
        with pytest.raises(KMLParseError):
            Snippet.from_string('<Snippet maxLines="abc">s</Snippet>', ns="")

    def test_invalid_int_attribute_is_left_out_when_not_strict(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        with caplog.at_level(logging.WARNING, logger="fastkml.helpers"):
            link = atom.Link.from_string(
                '<link xmlns="http://www.w3.org/2005/Atom" href="a" length="abc"/>',
                strict=False,
            )

        assert link.length is None
        assert link.href == "a"
        assert "expected: Integer" in caplog.text

    @pytest.mark.parametrize(("reader", "cls"), TYPED_READERS)
    @pytest.mark.parametrize("strict", [True, False])
    def test_blank_typed_value_is_absent(
        self,
        reader: GetKWArgs,
        cls: type[object],
        strict: bool,
    ) -> None:
        assert read(reader, cls, "  ", strict=strict) == {}

    @pytest.mark.parametrize(
        ("reader", "cls", "raw", "expected"),
        [
            (reader, cls, raw, expected)
            for readers, cls, raw, expected in (
                ((attribute_int_kwarg, subelement_int_kwarg), int, " 3\n", 3),
                ((attribute_float_kwarg, subelement_float_kwarg), float, " 1.5\n", 1.5),
                (
                    (attribute_enum_kwarg, subelement_enum_kwarg),
                    AltitudeMode,
                    " absolute\n",
                    AltitudeMode.absolute,
                ),
            )
            for reader in readers
        ],
    )
    def test_padding_around_typed_value_is_ignored(
        self,
        reader: GetKWArgs,
        cls: type[object],
        raw: str,
        expected: float | Enum,
    ) -> None:
        assert read(reader, cls, raw, strict=True) == {"c": expected}


class TestLxml(Lxml, TestAttributeKinds):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestAttributeKinds):
    """Test with pyuppsala."""


class TestLeptris(Leptris, TestAttributeKinds):
    """Test with leptris."""
