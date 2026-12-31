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

"""
The operations fastkml needs from the configured etree backend.

The differences between the backends are dealt with here, by what a backend can
do and not by its name, as any module with an `ElementTree` interface can be used.
The backend is looked up in `config.etree` on every call, as it can be changed at
any time.
"""

from pathlib import Path
from typing import IO
from typing import AnyStr
from typing import cast

from fastkml import config
from fastkml.types import CDATA
from fastkml.types import Element

__all__ = [
    "describe",
    "element",
    "element_text",
    "from_str",
    "parse",
    "subelement",
    "to_str",
]


def element(tag: str, *, default_ns: str | None = None) -> Element:
    """
    Create an element.

    Args:
    ----
        tag: The tag of the element.
        default_ns: The URI to declare as the default namespace, if the backend
            can do so.

    """
    new: Element = config.etree.Element(tag)
    if default_ns is None or not hasattr(new, "nsmap"):
        return new
    # lxml-stubs' `_NSMapArg` does not model the `None` key.
    return config.etree.Element(
        tag,
        nsmap={None: default_ns},  # type: ignore[dict-item]
    )


def subelement(parent: Element, tag: str) -> Element:
    """Create an element and append it to `parent`."""
    return config.etree.SubElement(parent, tag)


def element_text(value: str) -> str:
    """Wrap CDATA values for backends which can write CDATA sections."""
    if isinstance(value, CDATA) and hasattr(config.etree, "CDATA"):
        return cast("str", config.etree.CDATA(value))
    return value


def to_str(element: Element, *, pretty: bool) -> str:
    """Serialize an element, pretty printed if asked for and supported."""
    try:
        return config.etree.tostring(element, encoding="unicode", pretty_print=pretty)
    except TypeError:
        return config.etree.tostring(element, encoding="unicode")


def describe(element: Element, *, pretty: bool = False) -> str:
    """
    Serialize an element to show it in an error message.

    Only backends which validate against a schema are asked to pretty print.
    """
    if pretty:
        data = config.etree.tostring(element, encoding="UTF-8", pretty_print=True)
    else:
        data = config.etree.tostring(element, encoding="UTF-8")
    return data.decode("UTF-8")


def from_str(text: str | bytes) -> Element:
    """
    Parse a string and return its root element.

    `bytes` are passed to the parser unchanged, which decodes them.
    """
    if isinstance(text, str):
        # lxml rejects a `str` with an XML encoding declaration
        # (`<?xml ... encoding="..."?>`); bytes let it honor the declared encoding.
        text = text.encode("utf-8")
    return config.etree.fromstring(text)


def _parser() -> object:
    """Create the most lenient parser for large documents the backend has."""
    try:
        return config.etree.XMLParser(huge_tree=True, recover=True)
    except NotImplementedError:
        # e.g. pyuppsala does not support recover-mode parsing.
        return config.etree.XMLParser(huge_tree=True)


def parse(file: Path | str | IO[AnyStr]) -> Element:
    """
    Parse a file and return its root element.

    Large documents are accepted, and malformed ones are recovered from, if the
    backend supports it.
    """
    try:
        parser = _parser()
    except TypeError:
        # e.g. the standard library has neither option.
        return config.etree.parse(file).getroot()
    return config.etree.parse(file, parser=parser).getroot()
