# Copyright (C) 2024  Christian Ledermann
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
"""Test the validator module."""

from pathlib import Path
from typing import Final
from unittest import mock

import pytest

from fastkml import atom
from fastkml import config
from fastkml.validator import assert_valid
from fastkml.validator import get_schema_parser
from fastkml.validator import validate
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary

TEST_DIR: Final = Path(__file__).parent


def test_assert_valid_without_assert_method() -> None:
    """Schema parsers without `assert_` are checked with `assertValid`."""
    schema_parser = mock.Mock(spec=["assertValid"])
    element = config.etree.Element("kml")

    assert_valid(schema_parser, element)

    schema_parser.assertValid.assert_called_once_with(element)


def test_assert_valid_without_assert_method_invalid() -> None:
    """The backend's own exception is re-raised as an `AssertionError`."""
    error = ValueError("invalid element")
    schema_parser = mock.Mock(spec=["assertValid"])
    schema_parser.assertValid.side_effect = error

    with pytest.raises(AssertionError, match=r"^invalid element$") as exc_info:
        assert_valid(schema_parser, config.etree.Element("kml"))

    assert exc_info.value.__cause__ is error


class TestStdLibrary(StdLibrary):
    def setup_method(self) -> None:
        """Invalidate the cache before each test."""
        get_schema_parser.cache_clear()
        super().setup_method()

    def test_validate(self) -> None:
        assert (
            validate(
                file_to_validate=TEST_DIR
                / "ogc_conformance"
                / "data"
                / "kml"
                / "Document-clean.kml",
            )
            is None
        )

    def test_validate_require_element_or_path(self) -> None:
        with pytest.raises(
            ValueError,
            match=r"^Either element or file_to_validate must be provided.$",
        ):
            validate()

    def test_validate_mutual_exclusive_element_and_path(self) -> None:
        with pytest.raises(
            ValueError,
            match=r"^Only one of element and file_to_validate can be provided.$",
        ):
            validate(
                element=atom.Link().etree_element(),
                file_to_validate=TEST_DIR / "test.xml",
            )


class TestLxml(Lxml):
    def setup_method(self) -> None:
        """Invalidate the cache before each test."""
        get_schema_parser.cache_clear()
        super().setup_method()

    def test_validate(self) -> None:
        assert validate(
            file_to_validate=TEST_DIR
            / "ogc_conformance"
            / "data"
            / "kml"
            / "Document-clean.kml",
        )

    def test_validate_element(self) -> None:
        link = atom.Link(
            ns="{http://www.w3.org/2005/Atom}",
            href="#here",
            rel="alternate",
            type="text/html",
            hreflang="en",
            title="Title",
            length=3456,
        )
        assert validate(element=link.etree_element())

    def test_validate_invalid_element(self) -> None:
        link = atom.Link(
            ns="{http://www.w3.org/2005/Atom}",
            href="",
            rel="alternate",
            type="text/html",
            hreflang="en",
            title="Title",
            length=3456,
        )

        with pytest.raises(AssertionError):
            validate(element=link.etree_element())

    def test_get_schema_parser(self) -> None:
        path = TEST_DIR / "ogc_conformance" / "data" / "atom-author-link.xsd"
        assert get_schema_parser(path)

    def test_validate_empty_element(self) -> None:
        element = config.etree.Element("kml")
        with pytest.raises(
            AssertionError,
            match=(
                r"^Element 'kml': "
                "No matching global declaration available for the validation root.$"
            ),
        ):
            assert validate(element=element)

    def test_validate_logs_parent_of_invalid_element(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """
        A user with invalid KML is shown the element around the error.

        Showing the whole document, or no XML at all, makes the fault hard to find.
        """
        element = config.etree.fromstring(
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark>'
            "<name>Town</name><visibility>maybe</visibility>"
            "</Placemark></Document></kml>",
        )

        with pytest.raises(AssertionError):
            validate(element=element)

        # pyrefly: ignore[bad-index, unsupported-operation]
        assert caplog.records[0].args[1].startswith("<Placemark")  # ty: ignore[invalid-argument-type, not-subscriptable]

    def test_validate_logs_non_ascii_text_unescaped(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """
        A user with non-ASCII text, such as place names, can read it in the context.

        Numeric character references cannot be matched to the source document.
        """
        element = config.etree.fromstring(
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark>'
            "<name>Zürich</name><visibility>maybe</visibility>"
            "</Placemark></Document></kml>",
        )

        with pytest.raises(AssertionError):
            validate(element=element)

        # pyrefly: ignore[bad-index, not-iterable, unsupported-operation]
        assert "<name>Zürich</name>" in caplog.records[0].args[1]  # ty: ignore[invalid-argument-type, not-subscriptable, unsupported-operator]

    def test_validate_element_against_custom_schema(self, tmp_path: Path) -> None:
        """
        A caller's own XSD is used, not silently the bundled OGC KML 2.2 schema.

        Source: fastkml/validator.py, `validate` docstring (`schema` is the path
        to the XML schema file).
        """
        schema = tmp_path / "custom.xsd"
        schema.write_text(
            '<schema xmlns="http://www.w3.org/2001/XMLSchema">'
            '<element name="custom" type="string"/>'
            "</schema>",
        )
        element = config.etree.Element("custom")

        assert validate(schema=schema, element=element)

    def test_validate_logs_indented_xml_context(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """No business rule could be found for this behaviour."""
        element = config.etree.fromstring(
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark>'
            "<name>Town</name><visibility>maybe</visibility>"
            "</Placemark></Document></kml>",
        )

        with pytest.raises(AssertionError):
            validate(element=element)

        # pyrefly: ignore[bad-index, not-iterable, unsupported-operation]
        assert "\n  <name>Town</name>\n" in caplog.records[0].args[1]  # ty: ignore[invalid-argument-type, not-subscriptable, unsupported-operator]


class TestPyuppsala(Pyuppsala):
    def setup_method(self) -> None:
        """Invalidate the cache before each test."""
        get_schema_parser.cache_clear()
        super().setup_method()

    def test_validate(self) -> None:
        assert validate(
            file_to_validate=TEST_DIR
            / "ogc_conformance"
            / "data"
            / "kml"
            / "Document-clean.kml",
        )

    def test_validate_element(self) -> None:
        link = atom.Link(
            ns="{http://www.w3.org/2005/Atom}",
            href="#here",
            rel="alternate",
            type="text/html",
            hreflang="en",
            title="Title",
            length=3456,
        )
        assert validate(element=link.etree_element())

    def test_validate_invalid_element(self) -> None:
        link = atom.Link(
            ns="{http://www.w3.org/2005/Atom}",
            href="",
            rel="alternate",
            type="text/html",
            hreflang="en",
            title="Title",
            length=3456,
        )

        with pytest.raises(AssertionError):
            validate(element=link.etree_element())

    def test_get_schema_parser(self) -> None:
        path = TEST_DIR / "ogc_conformance" / "data" / "atom-author-link.xsd"
        assert get_schema_parser(path)

    def test_validate_empty_element(self) -> None:
        """
        Pyuppsala's XSD validator reports a different message than lxml's.

        Same "root element has no matching global declaration" case, just a
        different wording.
        """
        element = config.etree.Element("kml")
        with pytest.raises(
            AssertionError,
            match=r"^No element declaration found for 'kml' and no xsi:type supplied$",
        ):
            assert validate(element=element)


class TestLeptris(Leptris):  # pragma: no cover
    def setup_method(self) -> None:
        """Invalidate the cache before each test."""
        get_schema_parser.cache_clear()
        super().setup_method()

    def test_validate(self) -> None:
        assert validate(
            file_to_validate=TEST_DIR
            / "ogc_conformance"
            / "data"
            / "kml"
            / "Document-clean.kml",
        )

    def test_validate_element(self) -> None:
        link = atom.Link(
            ns="{http://www.w3.org/2005/Atom}",
            href="#here",
            rel="alternate",
            type="text/html",
            hreflang="en",
            title="Title",
            length=3456,
        )
        assert validate(element=link.etree_element())

    def test_validate_invalid_element(self) -> None:
        link = atom.Link(
            ns="{http://www.w3.org/2005/Atom}",
            href="",
            rel="alternate",
            type="text/html",
            hreflang="en",
            title="Title",
            length=3456,
        )

        with pytest.raises(AssertionError):
            validate(element=link.etree_element())

    def test_get_schema_parser(self) -> None:
        path = TEST_DIR / "ogc_conformance" / "data" / "atom-author-link.xsd"
        assert get_schema_parser(path)

    def test_validate_empty_element(self) -> None:
        """
        Leptris' XSD validator reports a different message than lxml's.

        Same "root element has no matching global declaration" case, just a
        different wording.
        """
        element = config.etree.Element("kml")
        with pytest.raises(
            AssertionError,
            match=r"^element 'kml': element 'kml': not declared \(strict\)$",
        ):
            assert validate(element=element)


def test_assert_valid_prefers_assert_method() -> None:
    """No business rule could be found for this behaviour."""
    schema_parser = mock.Mock(spec=["assert_", "assertValid"])
    element = config.etree.Element("kml")

    assert_valid(schema_parser, element)

    schema_parser.assert_.assert_called_once_with(element)
    schema_parser.assertValid.assert_not_called()
