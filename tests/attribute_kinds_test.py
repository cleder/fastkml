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
from fastkml.registry import GetKWArgs
from tests.base import StdLibrary

TYPED_READERS: tuple[tuple[GetKWArgs, type[object]], ...] = (
    (attribute_int_kwarg, int),
    (attribute_float_kwarg, float),
    (attribute_enum_kwarg, AltitudeMode),
)


def read(
    reader: GetKWArgs,
    cls: type[object],
    raw: str,
    *,
    strict: bool,
) -> dict[str, int | float | Enum]:
    element = config.etree.Element("a")
    element.set("b", raw)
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

    def test_invalid_int_attribute_is_left_out_when_not_strict(self) -> None:
        link = atom.Link.from_string(
            '<link xmlns="http://www.w3.org/2005/Atom" href="a" length="abc"/>',
            strict=False,
        )

        assert link.length is None
        assert link.href == "a"

    @pytest.mark.parametrize(("reader", "cls"), TYPED_READERS)
    @pytest.mark.parametrize("strict", [True, False])
    def test_blank_typed_attribute_is_absent(
        self,
        reader: GetKWArgs,
        cls: type[object],
        strict: bool,
    ) -> None:
        assert read(reader, cls, "  ", strict=strict) == {}

    @pytest.mark.parametrize(
        ("reader", "cls", "raw", "expected"),
        [
            (attribute_int_kwarg, int, " 3\n", 3),
            (attribute_float_kwarg, float, " 1.5\n", 1.5),
            (attribute_enum_kwarg, AltitudeMode, " absolute\n", AltitudeMode.absolute),
        ],
    )
    def test_padding_around_typed_attribute_is_ignored(
        self,
        reader: GetKWArgs,
        cls: type[object],
        raw: str,
        expected: float | Enum,
    ) -> None:
        assert read(reader, cls, raw, strict=True) == {"c": expected}
