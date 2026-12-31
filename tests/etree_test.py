# Copyright (C) 2026  Christian Ledermann
#
# This library is free software; you can redistribute it and/or modify it under
# the terms of the GNU Lesser General Public License as published by the Free
# Software Foundation; either version 2.1 of the License, or (at your option)
# any later version.

"""Test the operations on the configured etree backend."""

import io
from unittest import mock

import pytest

from fastkml import _etree
from fastkml import config
from fastkml import kml
from fastkml.types import CDATA
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary

KML_NS = "http://www.opengis.net/kml/2.2"
DOCUMENT = f'<kml xmlns="{KML_NS}"/>'


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_element_declares_the_default_namespace_if_supported(self) -> None:
        element = _etree.element(f"{{{KML_NS}}}kml", default_ns=KML_NS)

        assert "nsmap" not in element.attrib
        if hasattr(element, "nsmap"):
            assert f'xmlns="{KML_NS}"' in _etree.to_str(element, pretty=False)

    def test_subelement(self) -> None:
        parent = _etree.element("parent")

        child = _etree.subelement(parent, "child")

        assert list(parent) == [child]

    def test_cdata(self) -> None:
        element = _etree.element("description")

        element.text = _etree.element_text(CDATA("<b>"))

        expected = "<![CDATA[<b>]]>" if hasattr(config.etree, "CDATA") else "&lt;b&gt;"
        assert expected in _etree.describe(element)

    def test_from_str_with_encoding_declaration(self) -> None:
        root = _etree.from_str(f'<?xml version="1.0" encoding="UTF-8"?>{DOCUMENT}')

        assert root.tag == f"{{{KML_NS}}}kml"

    def test_from_str_with_bytes(self) -> None:
        root = _etree.from_str(DOCUMENT.encode())

        assert root.tag == f"{{{KML_NS}}}kml"

    def test_parser_without_the_options_of_a_backend(self) -> None:
        with mock.patch.object(config, "etree") as etree:
            etree.XMLParser.side_effect = [NotImplementedError, TypeError]

            _etree.parse("file.kml")

        etree.parse.assert_called_once_with("file.kml")

    def test_parse(self) -> None:
        root = _etree.parse(io.BytesIO(DOCUMENT.encode()))

        assert root.tag == f"{{{KML_NS}}}kml"

    def test_parse_and_validate(self) -> None:
        root = kml.parse_and_validate(
            io.BytesIO(DOCUMENT.encode()),
            strict=True,
            validate=True,
        )

        assert root.tag == f"{{{KML_NS}}}kml"

    def test_type_error_while_validating_is_not_swallowed(self) -> None:
        with (
            mock.patch.object(kml.validator, "validate", side_effect=TypeError("boom")),
            pytest.raises(TypeError, match="boom"),
        ):
            kml.KML.parse(io.BytesIO(DOCUMENT.encode()))

    def test_backend_is_looked_up_on_every_call(self) -> None:
        with mock.patch.object(config, "etree") as etree:
            _etree.subelement(mock.sentinel.parent, "child")

        etree.SubElement.assert_called_once_with(mock.sentinel.parent, "child")


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""


class TestLeptris(Leptris, TestStdLibrary):
    """Test with leptris."""
