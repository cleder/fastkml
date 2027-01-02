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

"""Test that parsing keeps the order of the children in the file."""

from fastkml import kml
from fastkml.containers import Document
from fastkml.containers import Folder
from fastkml.features import Placemark
from fastkml.geometry import LineString
from fastkml.geometry import MultiGeometry
from fastkml.geometry import Point
from fastkml.geometry import Polygon
from fastkml.gx.track import Track
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary

FEATURES = (
    "<Placemark><name>p</name></Placemark>"
    "<Folder><name>f</name></Folder>"
    "<GroundOverlay><name>o</name></GroundOverlay>"
    "<Placemark><name>q</name></Placemark>"
)

GEOMETRIES = (
    "<Polygon><outerBoundaryIs><LinearRing>"
    "<coordinates>0,0 1,0 1,1 0,0</coordinates>"
    "</LinearRing></outerBoundaryIs></Polygon>"
    "<gx:Track><when>2020-01-01</when><gx:coord>0 0</gx:coord></gx:Track>"
    "<Point><coordinates>0,0</coordinates></Point>"
    "<LineString><coordinates>0,0 1,1</coordinates></LineString>"
)


def document(children: str) -> kml.KML:
    return kml.KML.from_string(
        '<kml xmlns="http://www.opengis.net/kml/2.2" '
        'xmlns:gx="http://www.google.com/kml/ext/2.2">'
        f"{children}</kml>",
    )


class TestChildOrder(StdLibrary):
    def test_folder_keeps_the_order_of_its_features(self) -> None:
        folder = document(f"<Folder>{FEATURES}</Folder>").features[0]

        assert isinstance(folder, Folder)
        assert [feature.name for feature in folder.features] == ["p", "f", "o", "q"]

    def test_document_keeps_the_order_of_its_features(self) -> None:
        doc = document(f"<Document>{FEATURES}</Document>").features[0]

        assert isinstance(doc, Document)
        assert [feature.name for feature in doc.features] == ["p", "f", "o", "q"]

    def test_multi_geometry_keeps_the_order_of_its_geometries(self) -> None:
        placemark = document(
            f"<Placemark><MultiGeometry>{GEOMETRIES}</MultiGeometry></Placemark>",
        ).features[0]

        assert isinstance(placemark, Placemark)
        assert isinstance(placemark.kml_geometry, MultiGeometry)
        assert [type(g) for g in placemark.kml_geometry.kml_geometries] == [
            Polygon,
            Track,
            Point,
            LineString,
        ]

    def test_feature_keeps_the_order_of_its_styles(self) -> None:
        placemark = document(
            '<Placemark><StyleMap id="a"/><Style id="b"/><StyleMap id="c"/>'
            "</Placemark>",
        ).features[0]

        assert isinstance(placemark, Placemark)
        assert [style.id for style in placemark.styles] == ["a", "b", "c"]


class TestChildOrderLxml(Lxml, TestChildOrder):
    """Test with lxml."""


class TestChildOrderPyuppsala(Pyuppsala, TestChildOrder):
    """Test with pyuppsala."""


class TestChildOrderLeptris(Leptris, TestChildOrder):
    """Test with leptris."""
