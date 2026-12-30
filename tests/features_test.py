# Copyright (C) 2021 -2023  Christian Ledermann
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

import datetime as dt

import pytest
from dateutil.tz import tzutc
from pygeoif import geometry as geo

import fastkml
from fastkml import atom
from fastkml import data
from fastkml import features
from fastkml import geometry
from fastkml import links
from fastkml import styles
from fastkml import times
from fastkml import views
from fastkml.enums import AltitudeMode
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_feature_base(self) -> None:
        f = features._Feature(name="A Feature")
        assert f.name == "A Feature"
        assert f.visibility is None
        assert f.isopen is None
        assert f.atom_author is None
        assert f.atom_link is None
        assert f.address is None
        assert f.snippet is None
        assert f.description is None
        assert f.styles == []
        assert f.times is None
        assert "_Feature>" in str(f.to_string())

    def test_placemark_empty_str_roundtrip(self) -> None:
        pm = features.Placemark()

        new_pm = features.Placemark.from_string(str(pm.to_string()))

        assert new_pm == pm

    @pytest.mark.parametrize(
        "tag",
        ["Point", "LineString", "LinearRing", "Polygon", "MultiGeometry"],
    )
    def test_placemark_empty_geometry(self, tag: str) -> None:
        """An empty geometry is distinct from an absent one."""
        pm = features.Placemark.from_string(
            '<Placemark xmlns="http://www.opengis.net/kml/2.2">'
            f'<{tag} id="pending"/></Placemark>',
        )

        again = features.Placemark.from_string(pm.to_string())

        assert again.kml_geometry is not None
        assert not again.kml_geometry
        assert again.geometry is None
        assert again == pm

    @staticmethod
    def test_placemark_empty_members() -> None:
        """Empty members keep their position and attributes next to a valid point."""
        pm = features.Placemark.from_string(
            '<Placemark xmlns="http://www.opengis.net/kml/2.2"><MultiGeometry>'
            '<Point id="start"><altitudeMode>absolute</altitudeMode></Point>'
            "<Point><coordinates>1,2</coordinates></Point>"
            "<MultiGeometry><Polygon><outerBoundaryIs>"
            '<LinearRing id="ring"/></outerBoundaryIs></Polygon></MultiGeometry>'
            "</MultiGeometry></Placemark>",
        )

        again = features.Placemark.from_string(pm.to_string())

        assert again == pm
        assert isinstance(again.kml_geometry, geometry.MultiGeometry)
        first, _, last = again.kml_geometry.kml_geometries
        assert isinstance(first, geometry.Point)
        assert first.id == "start"
        assert first.altitude_mode == AltitudeMode.absolute
        assert isinstance(last, geometry.MultiGeometry)
        polygon = last.kml_geometries[0]
        assert isinstance(polygon, geometry.Polygon)
        assert polygon.outer_boundary is not None
        assert polygon.outer_boundary.kml_geometry is not None
        assert polygon.outer_boundary.kml_geometry.id == "ring"

    def test_placemark_camera_str_roundtrip(self) -> None:
        camera = views.Camera(
            latitude=37.0,
            longitude=-122.0,
            altitude=0.0,
            roll=0.0,
            tilt=0.0,
            heading=0.0,
        )
        pm = features.Placemark(view=camera)

        new_pm = features.Placemark.from_string(str(pm.to_string()))

        assert new_pm == pm

    def test_placemark_timespan_str_roundtrip(self) -> None:
        time_span = times.TimeSpan(
            begin=times.KmlDateTime(
                dt=dt.datetime(
                    2012,
                    3,
                    5,
                    0,
                    48,
                    32,
                    tzinfo=tzutc(),
                ),
            ),
            end=times.KmlDateTime(dt=dt.date(2012, 4, 5)),
        )
        pm = features.Placemark(times=time_span)

        new_pm = features.Placemark.from_string(str(pm.to_string()))

        assert new_pm == pm
        assert new_pm.times == time_span

    def test_placemark_geometry_parameter_set(self) -> None:
        """Placemark object can be created with geometry parameter."""
        geometry = geo.Point(10, 20)

        placemark = features.Placemark(geometry=geometry)

        assert placemark.name is None
        assert placemark.description is None
        assert placemark.visibility is None
        assert placemark.geometry == geometry
        assert placemark.style_url is None
        assert "Point" in placemark.to_string()

    def test_placemark_kml_geometry_parameter_set(self) -> None:
        pt = geo.Point(10, 20)
        point = geometry.Point(geometry=pt)

        placemark = features.Placemark(kml_geometry=point)

        assert placemark.geometry == pt

    def test_placemark_geometry_and_kml_geometry_parameter_set(self) -> None:
        pt = geo.Point(10, 20)
        point = geometry.Point(geometry=pt)

        with pytest.raises(
            ValueError,
            match=r"^You can only specify one of kml_geometry or geometry$",
        ):
            features.Placemark(geometry=pt, kml_geometry=point)

    def test_network_link_with_link_parameter_only(self) -> None:
        """Test NetworkLink object with Link parameter only."""
        network_link = features.NetworkLink(
            link=links.Link(href="http://example.com/kml_file.kml"),
        )

        assert network_link.link is not None
        assert network_link.link.href == "http://example.com/kml_file.kml"
        assert bool(network_link)

    def test_network_link_with_no_link_parameter_only(self) -> None:
        """NetworkLink object with no Link."""
        network_link = features.NetworkLink(link=None)

        assert not bool(network_link)

    def test_network_link_with_optional_parameters(self) -> None:
        """NetworkLink object with optional parameters."""
        network_link = features.NetworkLink(
            name="My NetworkLink",
            visibility=True,
            isopen=False,
            atom_link=atom.Link(href="http://example.com/kml_file.kml"),
            refresh_visibility=True,
            fly_to_view=True,
            link=links.Link(href="http://example.com/kml_file.kml"),
            id="networklink1",
            target_id="target1",
            atom_author=atom.Author(name="John Doe"),
            address="123 Main St",
            phone_number="555-1234",
            snippet=features.Snippet(text="This is a snippet"),
            description="This is a description",
            view=views.LookAt(latitude=37.0, longitude=-122.0, altitude=0.0),
            style_url=styles.StyleUrl(url="#style1"),
            styles=[styles.Style(id="style1")],
        )

        assert network_link.name == "My NetworkLink"
        assert network_link.visibility
        assert network_link.isopen is False
        assert network_link.atom_link is not None
        assert network_link.atom_link.href == "http://example.com/kml_file.kml"
        assert network_link.refresh_visibility
        assert network_link.fly_to_view
        assert network_link.link is not None
        assert network_link.link.href == "http://example.com/kml_file.kml"
        assert network_link.id == "networklink1"
        assert network_link.target_id == "target1"
        assert network_link.atom_author is not None
        assert network_link.atom_author.name == "John Doe"
        assert network_link.address == "123 Main St"
        assert network_link.phone_number == "555-1234"
        assert network_link.snippet is not None
        assert network_link.snippet.text == "This is a snippet"
        assert network_link.description == "This is a description"
        assert network_link.view is not None
        assert network_link.view.latitude == 37.0
        assert network_link.view.longitude == -122.0
        assert network_link.view.altitude == 0.0
        assert network_link.style_url is not None
        assert network_link.style_url.url == "#style1"
        assert len(network_link.styles) == 1
        assert network_link.styles[0].id == "style1"
        assert bool(network_link)

    def test_network_link_read(self) -> None:
        doc = (
            '<kml:NetworkLink xmlns:atom="http://www.w3.org/2005/Atom" '
            'xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="networklink1" targetId="target1"><kml:name>My NetworkLink</kml:name>'
            "<kml:visibility>1</kml:visibility><kml:open>0</kml:open>"
            '<atom:link href="http://example.com/kml_file.kml" /><atom:author>'
            "<atom:name>John Doe</atom:name></atom:author>"
            "<kml:address>123 Main St</kml:address>"
            "<kml:phoneNumber>555-1234</kml:phoneNumber>"
            "<kml:Snippet>This is a snippet</kml:Snippet>"
            "<kml:description>This is a description</kml:description>"
            "<kml:LookAt><kml:longitude>-122.0</kml:longitude>"
            "<kml:latitude>37.0</kml:latitude><kml:altitude>0.0</kml:altitude>"
            "<kml:altitudeMode>relativeToGround</kml:altitudeMode></kml:LookAt>"
            '<kml:styleUrl>#style1</kml:styleUrl><kml:Style id="style1" />'
            "<kml:refreshVisibility>1</kml:refreshVisibility>"
            "<kml:flyToView>1</kml:flyToView>"
            "<kml:Link><kml:href>http://example.com/kml_file.kml</kml:href></kml:Link>"
            "</kml:NetworkLink>"
        )

        network_link = features.NetworkLink.from_string(doc)

        assert network_link.name == "My NetworkLink"
        assert network_link.visibility
        assert network_link.isopen is False
        assert network_link.atom_link is not None
        assert network_link.atom_link.href == "http://example.com/kml_file.kml"
        assert network_link.refresh_visibility
        assert network_link.fly_to_view
        assert network_link.link is not None
        assert network_link.link.href == "http://example.com/kml_file.kml"
        assert network_link.id == "networklink1"
        assert network_link.target_id == "target1"
        assert network_link.atom_author is not None
        assert network_link.atom_author.name == "John Doe"
        assert network_link.address == "123 Main St"
        assert network_link.phone_number == "555-1234"
        assert network_link.snippet is not None
        assert network_link.snippet.text == "This is a snippet"
        assert bool(network_link.snippet)
        assert network_link.description == "This is a description"
        assert network_link.view is not None
        assert network_link.view.latitude == 37.0
        assert network_link.view.longitude == -122.0
        assert network_link.view.altitude == 0.0
        assert network_link.style_url is not None
        assert network_link.style_url.url == "#style1"
        assert len(network_link.styles) == 1
        assert network_link.styles[0].id == "style1"
        assert bool(network_link)

    def test_network_link_custom_namespaces(self) -> None:
        """
        A caller's XML namespace and prefixes are kept on a NetworkLink.

        Otherwise it is written or parsed under the default KML namespace.
        """
        network_link = features.NetworkLink(
            ns="{http://example.com/ns}",
            name_spaces={"ex": "http://example.com/ns"},
        )

        assert network_link.ns == "{http://example.com/ns}"
        assert network_link.name_spaces["ex"] == "http://example.com/ns"

    def test_network_link_times_region_extended_data(self) -> None:
        """
        A NetworkLink keeps its time, Region and custom data.

        Otherwise users lose timeline placement, in-view loading or their own data.
        """
        time_stamp = times.TimeStamp(
            timestamp=times.KmlDateTime(dt=dt.date(2012, 4, 5)),
        )
        region = views.Region(id="region1")
        extended_data = data.ExtendedData()

        network_link = features.NetworkLink(
            times=time_stamp,
            region=region,
            extended_data=extended_data,
        )

        assert network_link.times is time_stamp
        assert network_link.region is region
        assert network_link.extended_data is extended_data

    def test_network_link_extra_keyword_arguments(self) -> None:
        """Extra keyword arguments on a NetworkLink are not silently discarded."""
        network_link = features.NetworkLink(custom_attribute="custom value")

        assert network_link.custom_attribute == "custom value"

    def test_network_link_repr_roundtrip(self) -> None:
        """
        A logged NetworkLink repr can be evaluated back into an equal object.

        Otherwise users cannot reconstruct it (see docs/HISTORY.md).
        """
        network_link = features.NetworkLink(
            link=links.Link(href="http://example.com/kml_file.kml"),
        )

        restored = eval(repr(network_link), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == network_link

    def test_placemark_custom_ns(self) -> None:
        """A Placemark in a chosen namespace is not silently written as KML 2.2."""
        ns = "{http://www.opengis.net/kml/2.1}"

        placemark = features.Placemark(ns=ns)

        assert placemark.ns == ns

    def test_placemark_region_parameter_set(self) -> None:
        """
        A feature keeps its Region.

        Otherwise the author's area of interest and level of detail are lost.
        """
        region = views.Region(id="region1")

        placemark = features.Placemark(region=region)

        assert placemark.region == region

    def test_placemark_additional_kwargs_set(self) -> None:
        """Extra keyword arguments on a Placemark are not silently discarded."""
        placemark = features.Placemark(custom_attribute="custom value")

        assert placemark.custom_attribute == "custom value"

    def test_placemark_geometry_parameter_uses_ns(self) -> None:
        """A Placemark and its geometry are not written with mixed KML namespaces."""
        ns = "{http://www.opengis.net/kml/2.1}"

        placemark = features.Placemark(ns=ns, geometry=geo.Point(10, 20))

        assert placemark.kml_geometry.ns == ns  # ty: ignore[missing-union-attribute]

    def test_placemark_geometry_parameter_uses_name_spaces(self) -> None:
        """A Placemark's custom prefixes are not lost on its geometry."""
        name_spaces = {"custom": "{http://example.com/custom}"}

        placemark = features.Placemark(
            name_spaces=name_spaces,
            geometry=geo.Point(10, 20),
        )

        assert placemark.kml_geometry.name_spaces["custom"] == name_spaces["custom"]  # ty: ignore[missing-union-attribute]

    def test_snippet_keeps_explicit_namespace(self) -> None:
        """A Snippet is written in the namespace the caller or parser gave it."""
        ns = "{http://earth.google.com/kml/2.1}"

        snippet = features.Snippet(ns=ns, text="Short Desc")

        assert snippet.ns == ns

    def test_snippet_uses_custom_name_spaces(self) -> None:
        """
        A Snippet honours the caller's namespace mapping.

        Otherwise it lands in the KML 2.2 namespace inside a custom-namespace file.
        """
        ns = "{http://earth.google.com/kml/2.1}"

        snippet = features.Snippet(name_spaces={"kml": ns}, text="Short Desc")

        assert snippet.name_spaces["kml"] == ns
        assert snippet.ns == ns

    def test_snippet_keeps_extra_keyword_arguments(self) -> None:
        """Extra keyword arguments on a Snippet are not silently lost."""
        snippet = features.Snippet(text="Short Desc", custom="value")

        assert snippet.custom == "value"

    def test_snippet_repr_can_be_evaluated(self) -> None:
        """A user can rebuild an equal Snippet from its printed repr."""
        snippet = features.Snippet(text="Short description", max_lines=2)

        new_snippet = eval(repr(snippet), {}, {"fastkml": fastkml})  # noqa: S307

        assert new_snippet == snippet

    def test_snippet_terse_omits_default_max_lines(self) -> None:
        """
        Terse output leaves out a Snippet's maxLines equal to the KML default (2).

        Otherwise users who ask for compact KML get redundant default values.
        """
        snippet = features.Snippet(text="Short description", max_lines=2)

        xml = snippet.to_string(verbosity=fastkml.enums.Verbosity.terse)  # ty: ignore[possibly-missing-submodule]

        assert "maxLines" not in xml

    def test_feature_keeps_extension_attributes(self) -> None:
        """
        Custom fields registered on a feature are kept, not silently lost.

        See docs/registry_and_serialization.md.
        """
        placemark = features.Placemark(audit_label="verified")

        assert placemark.audit_label == "verified"


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""
