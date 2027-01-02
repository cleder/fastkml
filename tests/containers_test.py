# Copyright (C) 2021 - 2023 Christian Ledermann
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

"""Test the kml classes."""

import pytest

from fastkml import atom
from fastkml import containers
from fastkml import data
from fastkml import features
from fastkml import kml
from fastkml import styles
from fastkml import views
from fastkml.enums import Verbosity
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_document_boolean_visibility(self) -> None:
        doc = """<kml xmlns="http://www.opengis.net/kml/2.2">
        <Document targetId="someTargetId">
          <name>Document.kml</name>
          <visibility>true</visibility>
          <open>1</open>
        </Document>
        </kml>"""

        k = kml.KML.from_string(doc, strict=False)
        assert isinstance(k.features[0], containers.Document)
        assert k.features[0].visibility
        assert k.features[0].isopen

    def test_document_boolean_open(self) -> None:
        doc = """<kml xmlns="http://www.opengis.net/kml/2.2">
        <Document targetId="someTargetId">
          <name>Document.kml</name>
          <visibility>0</visibility>
          <open>false</open>
        </Document>
        </kml>"""

        k = kml.KML.from_string(doc, strict=False)
        assert isinstance(k.features[0], containers.Document)
        assert k.features[0].visibility == 0
        assert k.features[0].isopen is False

    def test_document_boolean_visibility_invalid(self) -> None:
        doc = """<kml xmlns="http://www.opengis.net/kml/2.2">
        <Document targetId="someTargetId">
          <name>Document.kml</name>
          <visibility>invalid</visibility>
          <open>1</open>
        </Document>
        </kml>"""

        d = kml.KML.from_string(doc, strict=False)

        assert isinstance(d.features[0], containers.Document)
        assert d.features[0].visibility is None
        assert d.features[0].isopen

    def test_document_schemata_precede_features(self) -> None:
        """The KML schema requires `Schema` elements before any feature."""
        document = containers.Document(
            name="doc",
            features=[features.Placemark(), containers.Folder()],
            schemata=[data.Schema(id="a"), data.Schema(id="b")],
        )

        element = document.etree_element()

        assert [child.tag.split("}")[1] for child in element] == [
            "name",
            "Schema",
            "Schema",
            "Placemark",
            "Folder",
        ]
        assert [child.get("id") for child in element][1:3] == ["a", "b"]

    def test_container_creation(self) -> None:
        container = containers._Container(
            ns="ns",
            id="id",
            target_id="target_id",
            name="name",
        )
        assert container.ns == "ns"
        assert container.name == "name"

    def test_container_feature_append(self) -> None:
        container = containers._Container(
            ns="ns",
            id="id",
            target_id="target_id",
            name="name",
        )
        feature = features._Feature(name="new_feature")
        container.append(feature)
        assert feature in container.features
        with pytest.raises(ValueError, match=r"^Cannot append self$"):
            container.append(container)

    def test_document_container_get_style_url(self) -> None:
        document = containers.Document(
            name="Document",
            ns="ns",
            style_url=styles.StyleUrl(url="www.styleurl.com"),
        )
        assert document.get_style_by_url(style_url="www.styleurl.com") is None

    def test_document_container_get_style_url_id(self) -> None:
        style = styles.Style(id="style-0")
        document = containers.Document(
            name="Document",
            ns="ns",
            styles=[style],
        )
        assert document.get_style_by_url(style_url="#style-0") == style

    def test_get_style_by_url(self) -> None:
        doc = """<kml xmlns="http://www.opengis.net/kml/2.2">
        <Document>
          <name>Document.kml</name>
          <open>1</open>
          <Style id="exampleStyleDocument">
            <LabelStyle>
              <color>ff0000cc</color>
            </LabelStyle>
          </Style>
          <StyleMap id="styleMapExample">
            <Pair>
              <key>normal</key>
              <styleUrl>#normalState</styleUrl>
            </Pair>
            <Pair>
              <key>highlight</key>
              <styleUrl>#highlightState</styleUrl>
            </Pair>
          </StyleMap>
          <Style id="linestyleExample">
            <LineStyle>
              <color>7f0000ff</color>
              <width>4</width>
            </LineStyle>
          </Style>
        </Document>
        </kml>"""
        k = kml.KML.from_string(doc)
        assert len(k.features) == 1
        document = k.features[0]
        assert isinstance(document, containers.Document)

        style0 = document.get_style_by_url(
            "http://localhost:8080/somepath#exampleStyleDocument",
        )
        style1 = document.get_style_by_url("somepath#linestyleExample")
        style2 = document.get_style_by_url("#styleMapExample")

        assert isinstance(style0, styles.Style)
        assert isinstance(style0.styles[0], styles.LabelStyle)
        assert style0.id == "exampleStyleDocument"
        assert isinstance(style1, styles.Style)
        assert isinstance(style1.styles[0], styles.LineStyle)
        assert style1.id == "linestyleExample"
        assert isinstance(style2, styles.StyleMap)
        assert style2.id == "styleMapExample"

    def test_document_keeps_custom_namespaces(self) -> None:
        """
        A caller's KML namespace and extra prefixes are kept on a Document.

        Otherwise their KML is written under the wrong namespace.
        """
        document = containers.Document(
            ns="{http://example.com/kml}",
            name_spaces={"ex": "{http://example.com/ex}"},
        )

        assert document.ns == "{http://example.com/kml}"
        assert document.name_spaces["ex"] == "{http://example.com/ex}"

    def test_document_keeps_feature_metadata(self) -> None:
        """
        Information a user gives a Document must not be lost from the published KML.

        This covers targetId, atom link and author, address, phone number, snippet,
        style URL and region.
        """
        atom_link = atom.Link(href="http://example.com")
        atom_author = atom.Author(name="Jane Doe")
        snippet = features.Snippet(text="snippet")
        style_url = styles.StyleUrl(url="#style")
        region = views.Region(id="region-1")

        document = containers.Document(
            target_id="target-1",
            atom_link=atom_link,
            atom_author=atom_author,
            address="1 Main Street",
            phone_number="+1 555 0100",
            snippet=snippet,
            style_url=style_url,
            region=region,
        )

        assert document.target_id == "target-1"
        assert document.atom_link is atom_link
        assert document.atom_author is atom_author
        assert document.address == "1 Main Street"
        assert document.phone_number == "+1 555 0100"
        assert document.snippet is snippet
        assert document.style_url is style_url
        assert document.region is region

    def test_document_keeps_extra_keyword_arguments(self) -> None:
        """
        Extra keyword arguments are kept on a Document, not silently discarded.

        Extensions relying on them would otherwise lose their data.
        """
        document = containers.Document(custom_attribute="value")

        assert document.custom_attribute == "value"

    def test_document_terse_omits_default_values(self) -> None:
        """A user asking for terse KML gets a Document without KML default values."""
        document = containers.Document(visibility=True, isopen=False)

        element = document.etree_element(verbosity=Verbosity.terse)

        assert list(element) == []

    def test_container_keeps_custom_name_spaces(self) -> None:
        """
        Custom namespace declarations given to a Folder or Document are kept.

        Otherwise callers using extension namespaces cannot resolve them.
        """
        folder = containers.Folder(name_spaces={"x": "{http://example.com/x}"})

        assert folder.name_spaces["x"] == "{http://example.com/x}"

    def test_container_keeps_feature_metadata(self) -> None:
        """
        A Folder or Document keeps its link, author, contact details and region.

        Otherwise the publisher's link, attribution, address, phone number and
        Snippet are silently lost, and viewers no longer limit display to the Region.
        """
        atom_link = atom.Link(href="http://example.com")
        atom_author = atom.Author(name="John Doe")
        snippet = features.Snippet(text="Short description")
        region = views.Region(id="region-1")

        folder = containers.Folder(
            atom_link=atom_link,
            atom_author=atom_author,
            address="123 Main St",
            phone_number="555-1234",
            snippet=snippet,
            region=region,
        )

        assert folder.atom_link == atom_link
        assert folder.atom_author == atom_author
        assert folder.address == "123 Main St"
        assert folder.phone_number == "555-1234"
        assert folder.snippet == snippet
        assert folder.region == region

    def test_container_keeps_additional_keyword_arguments(self) -> None:
        """No business rule could be found for this behaviour."""
        folder = containers.Folder(custom_attribute="custom value")

        assert folder.custom_attribute == "custom value"


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""


class TestLeptris(Leptris, TestStdLibrary):
    """Test with leptris."""
