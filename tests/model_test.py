# Copyright (C) 2021 - 2023  Christian Ledermann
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

"""Test the kml overlay classes."""

from pygeoif.geometry import Point

import fastkml.links
import fastkml.model
from fastkml.enums import AltitudeMode
from fastkml.enums import Verbosity
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestModel(StdLibrary):
    def test_from_string(self) -> None:
        doc = (
            '<Model xmlns="http://www.opengis.net/kml/2.2">'
            "<altitudeMode>absolute</altitudeMode>"
            "<Location>"
            "<longitude>-123.115776547816</longitude>"
            "<latitude>49.279804095564</latitude>"
            "<altitude>21.614010375743</altitude>"
            "</Location>"
            "<Scale><x>1</x><y>1</y><z>1</z></Scale>"
            "<Link><href>http://barcelona.galdos.local/files/PublicLibrary.dae</href></Link>"
            '<ResourceMap id="map01">'
            "<Alias>"
            "<targetHref>http://barcelona.galdos.local/images/Concrete2.jpg</targetHref>"
            "<sourceHref>../images/Concrete.jpg</sourceHref>"
            "</Alias>"
            "</ResourceMap>"
            "</Model>"
        )

        model = fastkml.model.Model.from_string(doc)

        assert model.altitude_mode == AltitudeMode.absolute
        assert model.geometry == Point(
            -123.115776547816,
            49.279804095564,
            21.614010375743,
        )
        assert model == fastkml.model.Model(
            altitude_mode=AltitudeMode.absolute,
            location=fastkml.model.Location(
                altitude=21.614010375743,
                latitude=49.279804095564,
                longitude=-123.115776547816,
            ),
            orientation=None,
            scale=fastkml.model.Scale(
                x=1.0,
                y=1.0,
                z=1.0,
            ),
            link=fastkml.links.Link(
                href="http://barcelona.galdos.local/files/PublicLibrary.dae",
            ),
            resource_map=fastkml.model.ResourceMap(
                id="map01",
                aliases=[
                    fastkml.model.Alias(
                        target_href="http://barcelona.galdos.local/images/Concrete2.jpg",
                        source_href="../images/Concrete.jpg",
                    ),
                ],
            ),
        )

    def test_from_string_no_location(self) -> None:
        doc = (
            '<Model xmlns="http://www.opengis.net/kml/2.2">'
            "<altitudeMode>absolute</altitudeMode>"
            "<Scale><x>1</x><y>1</y><z>1</z></Scale>"
            "<Link><href>http://barcelona.galdos.local/files/PublicLibrary.dae</href></Link>"
            '<ResourceMap id="map01">'
            "<Alias>"
            "<targetHref>http://barcelona.galdos.local/images/Concrete2.jpg</targetHref>"
            "<sourceHref>../images/Concrete.jpg</sourceHref>"
            "</Alias>"
            "</ResourceMap>"
            "</Model>"
        )

        model = fastkml.model.Model.from_string(doc)

        assert model.altitude_mode == AltitudeMode.absolute
        assert model.geometry is None
        assert not model

    def test_from_string_invalid_location(self) -> None:
        doc = (
            '<Model xmlns="http://www.opengis.net/kml/2.2">'
            "<altitudeMode>absolute</altitudeMode>"
            "<Location>"
            "<longitude></longitude>"
            "<latitude>49.279804095564</latitude>"
            "<altitude>21.614010375743</altitude>"
            "</Location>"
            "<Scale><x>1</x><y>1</y><z>1</z></Scale>"
            "<Link><href>http://barcelona.galdos.local/files/PublicLibrary.dae</href></Link>"
            '<ResourceMap id="map01">'
            "<Alias>"
            "<targetHref>http://barcelona.galdos.local/images/Concrete2.jpg</targetHref>"
            "<sourceHref>../images/Concrete.jpg</sourceHref>"
            "</Alias>"
            "</ResourceMap>"
            "</Model>"
        )

        model = fastkml.model.Model.from_string(doc)

        assert model.altitude_mode == AltitudeMode.absolute
        assert model.geometry is None
        assert not model

    def test_location_from_string_invalid_location(self) -> None:
        doc = (
            '<Location xmlns="http://www.opengis.net/kml/2.2">'
            "<longitude></longitude>"
            "<latitude>49.279804095564</latitude>"
            "<altitude>21.614010375743</altitude>"
            "</Location>"
        )

        location = fastkml.model.Location.from_string(doc)

        assert location.altitude == 21.614010375743
        assert location.latitude == 49.279804095564
        assert location.geometry is None
        assert not location

    def test_scale_to_string_terse_default(self) -> None:
        scale = fastkml.model.Scale(x=1.0, y=1.0, z=1.0)
        xml = scale.to_string(verbosity=Verbosity.terse)

        assert "x>1.0</" not in xml
        assert "y>1.0</" not in xml
        assert "z>1.0</" not in xml
        assert not fastkml.model.Scale.from_string(xml)

    def test_resource_map_round_trip_keeps_one_sided_aliases(self) -> None:
        """
        A texture-path Alias with only a targetHref or a sourceHref is not lost.

        A KML user would otherwise silently lose it when the model is written out.
        """
        resource_map = fastkml.model.ResourceMap(
            aliases=[
                fastkml.model.Alias(
                    target_href="http://example.com/images/Concrete.jpg",
                ),
                fastkml.model.Alias(source_href="../images/Concrete.jpg"),
            ],
        )

        parsed = fastkml.model.ResourceMap.from_string(resource_map.to_string())

        assert parsed.aliases == resource_map.aliases

    def test_alias_keeps_namespace_settings(self) -> None:
        """
        An Alias uses the namespace and prefixes its author chose.

        Otherwise it is written in the default KML namespace or loses custom prefixes.
        """
        alias = fastkml.model.Alias(ns="", name_spaces={"custom": "{urn:custom}"})

        assert alias.ns == ""
        assert alias.name_spaces["custom"] == "{urn:custom}"

    def test_alias_keeps_id_and_target_id(self) -> None:
        """
        An Alias keeps its id and targetId.

        Without them KML authors cannot identify or reference it (e.g. in an Update).
        """
        alias = fastkml.model.Alias(id="alias01", target_id="target01")

        assert alias.id == "alias01"
        assert alias.target_id == "target01"

    def test_alias_repr_roundtrip(self) -> None:
        """
        A user can evaluate the repr of an Alias to rebuild an equal object.

        A broken repr fails with a syntax error. Source: docs/HISTORY.md.
        """
        alias = fastkml.model.Alias(
            id="alias01",
            target_href="http://barcelona.galdos.local/images/Concrete2.jpg",
            source_href="../images/Concrete.jpg",
        )

        new_alias = eval(repr(alias), {}, {"fastkml": fastkml})  # noqa: S307

        assert new_alias == alias

    def test_location_init_keeps_base_object_arguments(self) -> None:
        """
        A Location keeps the namespace, prefixes, id, targetId and extras given.

        Otherwise KML users get wrong element names, lose extension data or break
        the Update mechanism. Source: fastkml/kml_base.py.
        """
        location = fastkml.model.Location(
            ns="{http://example.com/ns}",
            name_spaces={"ex": "http://example.com/ex"},
            id="location-id",
            target_id="target-id",
            custom="value",
        )

        assert location.ns == "{http://example.com/ns}"
        assert location.name_spaces["ex"] == "http://example.com/ex"
        assert location.id == "location-id"
        assert location.target_id == "target-id"
        assert location.custom == "value"

    def test_location_repr_round_trip(self) -> None:
        """
        The repr of a Location is valid Python that rebuilds an equal object.

        Library users rely on it to reproduce objects from logs and debug output.
        """
        location = fastkml.model.Location(
            altitude=21.5,
            latitude=49.25,
            longitude=-123.5,
        )

        restored = eval(repr(location), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == location

    def test_init_keeps_namespaces(self) -> None:
        """
        A Model keeps the caller's KML namespace and prefix map.

        Otherwise it is serialised or queried under the wrong namespace.
        """
        model = fastkml.model.Model(
            ns="{urn:custom}",
            name_spaces={"custom": "urn:custom"},
        )

        assert model.ns == "{urn:custom}"
        assert model.name_spaces["custom"] == "urn:custom"

    def test_init_keeps_id_and_target_id(self) -> None:
        """
        A Model keeps its id and targetId.

        Otherwise the KML Update mechanism cannot identify or target it.
        """
        model = fastkml.model.Model(id="model-1", target_id="model-0")

        assert model.id == "model-1"
        assert model.target_id == "model-0"

    def test_init_keeps_extra_kwargs(self) -> None:
        """
        Extra attributes passed to a Model, e.g. by extensions, are kept.

        Otherwise that data is silently lost.
        """
        model = fastkml.model.Model(custom_attribute="custom value")

        assert model.custom_attribute == "custom value"

    def test_init_keeps_orientation(self) -> None:
        """
        A Model keeps its Orientation (heading, tilt, roll).

        Otherwise the viewer places the 3D model with the wrong rotation.
        """
        orientation = fastkml.model.Orientation(heading=45.0, tilt=10.0, roll=5.0)

        model = fastkml.model.Model(orientation=orientation)

        assert model.orientation == orientation

    def test_model_repr_roundtrip(self) -> None:
        """
        A user can evaluate the repr of a Model to rebuild an equal Model.

        A malformed repr breaks debugging. Source: tests/hypothesis/common.py.
        """
        model = fastkml.model.Model(
            altitude_mode=AltitudeMode.absolute,
            location=fastkml.model.Location(latitude=49.0, longitude=-123.0),
            link=fastkml.links.Link(href="model.dae"),
        )

        assert model == eval(  # noqa: S307
            repr(model),
            {},
            {"fastkml": fastkml, "AltitudeMode": AltitudeMode},
        )

    def test_orientation_without_angles_is_empty(self) -> None:
        """
        An Orientation without heading, tilt or roll is empty.

        Otherwise users get a spurious Orientation element in their Model's KML.
        """
        orientation = fastkml.model.Orientation()

        assert not orientation

    def test_orientation_keeps_namespaces(self) -> None:
        """
        An Orientation keeps the caller's KML namespace and prefixes.

        Otherwise its XML is written and looked up under the wrong namespace.
        """
        orientation = fastkml.model.Orientation(
            ns="{custom}",
            name_spaces={"custom": "{custom}"},
        )

        assert orientation.ns == "{custom}"
        assert orientation.name_spaces["custom"] == "{custom}"

    def test_orientation_keeps_ids(self) -> None:
        """
        An Orientation keeps its id and targetId.

        Otherwise users cannot identify or target it, e.g. with the KML Update
        mechanism. Source: fastkml/kml_base.py.
        """
        orientation = fastkml.model.Orientation(id="id-1", target_id="target-1")

        assert orientation.id == "id-1"
        assert orientation.target_id == "target-1"

    def test_orientation_keeps_angles(self) -> None:
        """
        A 3D model's heading, tilt and roll are kept.

        Otherwise it is placed with the wrong orientation and the KML loses the angles.
        """
        orientation = fastkml.model.Orientation(heading=10.0, tilt=20.0, roll=30.0)

        assert orientation.heading == 10.0
        assert orientation.tilt == 20.0
        assert orientation.roll == 30.0

    def test_orientation_repr_roundtrip(self) -> None:
        """
        A user can evaluate the repr of an Orientation to rebuild the same object.

        This also applies to the repr of a Model that contains one.
        """
        orientation = fastkml.model.Orientation(heading=1.0, tilt=2.0, roll=3.0)

        recreated = eval(repr(orientation), {}, {"fastkml": fastkml})  # noqa: S307

        assert recreated == orientation

    def test_resource_map_from_string_without_namespace(self) -> None:
        """
        A ResourceMap read from KML without a namespace stays unqualified.

        Otherwise it is written back with a namespace the rest of the document lacks.
        """
        resource_map = fastkml.model.ResourceMap.from_string("<ResourceMap/>", ns="")

        assert resource_map.ns == ""

    def test_resource_map_from_string_keeps_name_spaces(self) -> None:
        """A user's own namespace prefixes are kept on a parsed ResourceMap."""
        resource_map = fastkml.model.ResourceMap.from_string(
            '<ResourceMap xmlns="http://www.opengis.net/kml/2.2"/>',
            name_spaces={"ex": "http://example.com/ns"},
        )

        assert resource_map.name_spaces["ex"] == "http://example.com/ns"

    def test_resource_map_from_string_keeps_target_id(self) -> None:
        """
        A ResourceMap targetId survives reading the KML.

        It points at an object loaded in Google Earth; without it updates miss it.
        """
        resource_map = fastkml.model.ResourceMap.from_string(
            '<ResourceMap xmlns="http://www.opengis.net/kml/2.2" targetId="map01"/>',
        )

        assert resource_map.target_id == "map01"

    def test_resource_map_repr_roundtrip(self) -> None:
        """
        A user can evaluate the repr of a ResourceMap to rebuild an equal object.

        A broken repr, also as printed inside a Model, raises SyntaxError.
        """
        resource_map = fastkml.model.ResourceMap(
            id="map01",
            aliases=[
                fastkml.model.Alias(
                    target_href="http://barcelona.galdos.local/images/Concrete2.jpg",
                    source_href="../images/Concrete.jpg",
                ),
            ],
        )

        restored = eval(repr(resource_map), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == resource_map

    def test_scale_keeps_custom_namespaces(self) -> None:
        """
        A Scale keeps the caller's namespace and prefix map.

        Otherwise users of extension namespaces get it handled as default KML.
        """
        scale = fastkml.model.Scale(
            ns="{http://example.com/ns}",
            name_spaces={"ex": "{http://example.com/ns}"},
        )

        assert scale.ns == "{http://example.com/ns}"
        assert scale.name_spaces["ex"] == "{http://example.com/ns}"

    def test_scale_from_string_keeps_ids(self) -> None:
        """
        A Scale loaded from KML keeps its id and targetId.

        Otherwise users cannot reference it (e.g. in an Update) and the attributes
        disappear on re-serialisation.
        """
        doc = (
            '<Scale xmlns="http://www.opengis.net/kml/2.2" '
            'id="scale-1" targetId="target-1">'
            "<x>2</x>"
            "</Scale>"
        )

        scale = fastkml.model.Scale.from_string(doc)

        assert scale.id == "scale-1"
        assert scale.target_id == "target-1"

    def test_scale_repr_roundtrip(self) -> None:
        """
        A user can evaluate the repr of a Model's Scale to recreate an equal object.

        It is used to debug or reproduce documents. Source: docs/HISTORY.md.
        """
        scale = fastkml.model.Scale(x=1.0, y=2.0, z=3.0)

        restored = eval(repr(scale), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == scale

    def test_alias_keeps_extra_keyword_arguments(self) -> None:
        """No business rule could be found for this behaviour."""
        alias = fastkml.model.Alias(custom="value")

        assert alias.custom == "value"

    def test_orientation_keeps_extra_kwargs(self) -> None:
        """No business rule could be found for this behaviour."""
        orientation = fastkml.model.Orientation(custom_attribute="value")

        assert orientation.custom_attribute == "value"

    def test_resource_map_keeps_extra_keyword_arguments(self) -> None:
        """No business rule could be found for this behaviour."""
        resource_map = fastkml.model.ResourceMap(custom="value")

        assert resource_map.custom == "value"

    def test_scale_keeps_extra_keyword_arguments(self) -> None:
        """No business rule could be found for this behaviour."""
        scale = fastkml.model.Scale(custom="value")

        assert scale.custom == "value"


class TestModelLxml(Lxml, TestModel):
    pass


class TestModelPyuppsala(Pyuppsala, TestModel):
    pass


class TestModelLeptris(Leptris, TestModel):
    """Test with leptris."""
