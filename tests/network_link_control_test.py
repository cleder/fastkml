# Copyright (C) 2021 - 2022  Christian Ledermann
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

"""Test the Network Link Control classes."""

import datetime as dt
from collections.abc import Callable

import pygeoif.geometry as geo
import pytest
from dateutil.tz import tzutc

import fastkml
from fastkml import views
from fastkml.containers import Folder
from fastkml.enums import PairKey
from fastkml.exceptions import KMLParseError
from fastkml.features import Placemark
from fastkml.geometry import Coordinates
from fastkml.geometry import Point
from fastkml.gx import SimpleArrayData
from fastkml.gx.track import Track
from fastkml.gx.track import TrackItem
from fastkml.links import Icon
from fastkml.network_link_control import Change
from fastkml.network_link_control import Create
from fastkml.network_link_control import Delete
from fastkml.network_link_control import NetworkLinkControl
from fastkml.network_link_control import Update
from fastkml.styles import IconStyle
from fastkml.styles import Pair
from fastkml.styles import Style
from fastkml.styles import StyleMap
from fastkml.times import KmlDateTime
from fastkml.times import TimeSpan
from fastkml.times import TimeStamp
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


def _change_kml(inner: str) -> str:
    """Wrap a raw KML element in a NetworkLinkControl/Update/Change document."""
    return f"""
<kml:NetworkLinkControl xmlns:kml="http://www.opengis.net/kml/2.2">
  <kml:Update>
    <kml:targetHref>http://example.com/target.kml</kml:targetHref>
    <kml:Change>
      {inner}
    </kml:Change>
  </kml:Update>
</kml:NetworkLinkControl>
"""


_STYLE_CHANGE_KML = _change_kml(
    """<kml:Style targetId="mystyle">
        <kml:IconStyle>
          <kml:color>ff0000ff</kml:color>
        </kml:IconStyle>
      </kml:Style>""",
)

_POINT_CHANGE_KML = _change_kml(
    """<kml:Point targetId="point123">
        <kml:coordinates>-95.48,40.43,0</kml:coordinates>
      </kml:Point>""",
)

_INVALID_ALTITUDE_MODE_CHANGE_KML = _change_kml(
    """<kml:Point targetId="point123">
        <kml:altitudeMode>INVALID</kml:altitudeMode>
        <kml:coordinates>-95.48,40.43,0</kml:coordinates>
      </kml:Point>""",
)


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_network_link_control_obj(self) -> None:
        now = dt.datetime.now(tz=tzutc())
        kml_datetime = KmlDateTime(dt=now)
        view = views.Camera()

        network_control_obj = NetworkLinkControl(
            min_refresh_period=1.1,
            max_session_length=100.1,
            cookie="cookie",
            message="message",
            link_name="link_name",
            link_description="link_description",
            link_snippet="link_snippet",
            expires=kml_datetime,
            view=view,
        )

        assert network_control_obj.min_refresh_period == 1.1
        assert network_control_obj.max_session_length == 100.1
        assert network_control_obj.cookie == "cookie"
        assert network_control_obj.message == "message"
        assert network_control_obj.link_name == "link_name"
        assert network_control_obj.link_description == "link_description"
        assert network_control_obj.link_snippet == "link_snippet"
        assert str(network_control_obj.expires) == str(kml_datetime)
        assert str(network_control_obj.view) == str(view)

    def test_network_link_control_kml(self) -> None:
        doc = (
            '<kml:NetworkLinkControl xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:minRefreshPeriod>432000</kml:minRefreshPeriod>"
            "<kml:maxSessionLength>-1</kml:maxSessionLength>"
            "<kml:linkSnippet>A Snippet</kml:linkSnippet>"
            "<kml:expires>2008-05-30</kml:expires>"
            "</kml:NetworkLinkControl>"
        )

        nc = NetworkLinkControl.from_string(doc)

        day = dt.date(2008, 5, 30)
        kml_datetime = KmlDateTime(dt=day)

        nc_obj = NetworkLinkControl(
            min_refresh_period=432000,
            max_session_length=-1,
            link_snippet="A Snippet",
            expires=kml_datetime,
        )

        assert nc == nc_obj

    def test_update_obj(self) -> None:
        """Test Update object creation."""
        placemark = Placemark(id="pm1", target_id="pm1", name="Test Placemark")
        change = Change(objects=[placemark])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[change],
        )

        assert update.target_href == "http://example.com/target.kml"
        assert len(update.operations) == 1
        assert isinstance(update.operations[0], Change)
        assert len(update.operations[0].objects) == 1
        obj = update.operations[0].objects[0]
        assert isinstance(obj, Placemark)
        assert obj.name == "Test Placemark"

    def test_update_with_create(self) -> None:
        """Test Update with Create action."""
        # Create can only contain containers (Document, Folder) per the schema
        folder = Folder(id="new_folder", name="New Folder")
        create = Create(objects=[folder])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[create],
        )

        assert update.target_href == "http://example.com/target.kml"
        assert len(update.operations) == 1
        assert isinstance(update.operations[0], Create)
        assert len(update.operations[0].objects) == 1

    def test_update_with_delete(self) -> None:
        """Test Update with Delete action."""
        placemark = Placemark(target_id="delete_pm")
        delete = Delete(objects=[placemark])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[delete],
        )

        assert update.target_href == "http://example.com/target.kml"
        assert len(update.operations) == 1
        assert isinstance(update.operations[0], Delete)
        assert len(update.operations[0].objects) == 1

    def test_update_with_multiple_operations(self) -> None:
        """Test Update with multiple operations in order."""
        folder = Folder(id="new_folder", name="New Folder")
        create = Create(objects=[folder])

        placemark = Placemark(target_id="pm1", name="Updated Name")
        change = Change(objects=[placemark])

        delete_placemark = Placemark(target_id="pm2")
        delete = Delete(objects=[delete_placemark])

        update = Update(
            target_href="http://example.com/target.kml",
            operations=[create, change, delete],
        )

        assert update.target_href == "http://example.com/target.kml"
        assert len(update.operations) == 3
        assert isinstance(update.operations[0], Create)
        assert isinstance(update.operations[1], Change)
        assert isinstance(update.operations[2], Delete)

    def test_network_link_control_with_update(self) -> None:
        """Test NetworkLinkControl with Update."""
        placemark = Placemark(id="pm1", target_id="pm1", name="Updated Placemark")
        change = Change(objects=[placemark])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[change],
        )
        nlc = NetworkLinkControl(update=update)

        assert nlc.update is not None
        assert nlc.update.target_href == "http://example.com/target.kml"
        assert len(nlc.update.operations) == 1
        assert isinstance(nlc.update.operations[0], Change)

    def test_update_kml_roundtrip(self) -> None:
        """Test Update serialization and parsing roundtrip."""
        placemark = Placemark(id="pm1", target_id="pm1", name="Updated Placemark")
        change = Change(objects=[placemark])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[change],
        )
        nlc = NetworkLinkControl(update=update)

        # Serialize
        kml_string = nlc.to_string()

        # Parse back
        parsed_nlc = NetworkLinkControl.from_string(kml_string)

        assert parsed_nlc.update is not None
        assert parsed_nlc.update.target_href == "http://example.com/target.kml"
        assert len(parsed_nlc.update.operations) == 1
        assert isinstance(parsed_nlc.update.operations[0], Change)
        obj = parsed_nlc.update.operations[0].objects[0]
        assert isinstance(obj, Placemark)
        assert obj.name == "Updated Placemark"

    def test_update_kml_parsing(self) -> None:
        """Test parsing Update from KML string."""
        doc = """
        <kml:NetworkLinkControl xmlns:kml="http://www.opengis.net/kml/2.2">
          <kml:Update>
            <kml:targetHref>http://example.com/target.kml</kml:targetHref>
            <kml:Change>
              <kml:Placemark targetId="pm1">
                <kml:name>Changed Name</kml:name>
              </kml:Placemark>
            </kml:Change>
          </kml:Update>
        </kml:NetworkLinkControl>
        """

        nlc = NetworkLinkControl.from_string(doc)

        assert nlc.update is not None
        assert nlc.update.target_href == "http://example.com/target.kml"
        assert len(nlc.update.operations) == 1
        assert isinstance(nlc.update.operations[0], Change)
        obj = nlc.update.operations[0].objects[0]
        assert isinstance(obj, Placemark)
        assert obj.name == "Changed Name"
        assert obj.target_id == "pm1"

    def test_create_kml_parsing_without_namespace(self) -> None:
        """
        Parsing KML without a namespace must not silently lose features.

        A user would otherwise lose those listed in an Update's Create.
        """
        create = Create.from_string(
            '<Create><Folder targetId="f1"/></Create>',
            ns="",
        )

        assert [obj.target_id for obj in create.objects] == ["f1"]

    @pytest.mark.parametrize(
        ("make_obj", "expected_type", "target_id"),
        [
            pytest.param(
                lambda: Style(
                    target_id="style1",
                    styles=[IconStyle(icon_href="http://example.com/icon.png")],
                ),
                Style,
                "style1",
                id="style",
            ),
            pytest.param(
                lambda: StyleMap(
                    target_id="sm1",
                    pairs=[Pair(key=PairKey.normal, style_url="#style1")],
                ),
                StyleMap,
                "sm1",
                id="stylemap",
            ),
            pytest.param(
                lambda: Point(
                    target_id="point1",
                    kml_coordinates=Coordinates(coords=[(10.0, 20.0, 0.0)]),
                ),
                Point,
                "point1",
                id="point",
            ),
            pytest.param(
                lambda: TimeStamp(
                    target_id="ts1",
                    timestamp=KmlDateTime(
                        dt=dt.datetime(2024, 1, 1, tzinfo=tzutc()),
                    ),
                ),
                TimeStamp,
                "ts1",
                id="timestamp",
            ),
            pytest.param(
                lambda: TimeSpan(
                    target_id="tspan1",
                    begin=KmlDateTime(dt=dt.datetime(2024, 1, 1, tzinfo=tzutc())),
                ),
                TimeSpan,
                "tspan1",
                id="timespan",
            ),
        ],
    )
    def test_change_roundtrip(
        self,
        make_obj: Callable[[], Style | StyleMap | Point | TimeStamp | TimeSpan],
        expected_type: type,
        target_id: str,
    ) -> None:
        """Test Change with various object types can round-trip."""
        change = Change(objects=[make_obj()])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[change],
        )
        nlc = NetworkLinkControl(update=update)

        kml_string = nlc.to_string()
        parsed_nlc = NetworkLinkControl.from_string(kml_string)

        assert parsed_nlc.update is not None
        assert len(parsed_nlc.update.operations) == 1
        obj = parsed_nlc.update.operations[0].objects[0]
        assert isinstance(obj, expected_type)
        assert obj.target_id == target_id

    def test_change_with_mixed_objects(self) -> None:
        """Test Change with multiple different KML object types."""
        style = Style(styles=[IconStyle(icon_href="http://example.com/icon.png")])
        point = Point(
            target_id="point1",
            kml_coordinates=Coordinates(coords=[(10.0, 20.0)]),
        )
        change = Change(objects=[style, point])

        assert len(change.objects) == 2
        assert isinstance(change.objects[0], Style)
        assert isinstance(change.objects[1], Point)

    @pytest.mark.parametrize(
        ("doc", "expected_type", "target_id"),
        [
            pytest.param(_STYLE_CHANGE_KML, Style, "mystyle", id="style"),
            pytest.param(_POINT_CHANGE_KML, Point, "point123", id="point"),
        ],
    )
    def test_change_kml_parsing(
        self,
        doc: str,
        expected_type: type,
        target_id: str,
    ) -> None:
        """Test parsing a Change containing an element from a raw KML string."""
        nlc = NetworkLinkControl.from_string(doc)

        assert nlc.update is not None
        assert len(nlc.update.operations) == 1
        assert isinstance(nlc.update.operations[0], Change)
        obj = nlc.update.operations[0].objects[0]
        assert isinstance(obj, expected_type)
        assert obj.target_id == target_id

    def test_change_objects_rejects_non_iterable(self) -> None:
        """Test that a non-iterable objects argument raises TypeError."""
        with pytest.raises(TypeError, match="objects must be an iterable"):
            Change(objects=123)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    def test_change_objects_rejects_str(self) -> None:
        """Test that a str objects argument raises TypeError instead of exploding."""
        with pytest.raises(TypeError, match="objects must be an iterable"):
            Change(objects="abc")  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    def test_change_objects_rejects_bytes(self) -> None:
        """Test that a bytes objects argument raises TypeError instead of exploding."""
        with pytest.raises(TypeError, match="objects must be an iterable"):
            Change(objects=b"abc")  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    def test_change_with_gx_track_roundtrip(self) -> None:
        """Test Change with a gx:Track object can round-trip."""
        track = Track(
            target_id="track1",
            track_items=[
                TrackItem(
                    when=KmlDateTime(dt=dt.datetime(2024, 1, 1, tzinfo=tzutc())),
                    coord=geo.Point(10.0, 20.0, 0.0),
                ),
            ],
        )
        change = Change(objects=[track])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[change],
        )
        nlc = NetworkLinkControl(update=update)

        parsed_nlc = NetworkLinkControl.from_string(nlc.to_string())

        assert parsed_nlc.update is not None
        assert len(parsed_nlc.update.operations) == 1
        obj = parsed_nlc.update.operations[0].objects[0]
        assert isinstance(obj, Track)
        assert obj.target_id == "track1"

    def test_change_with_icon_roundtrip(self) -> None:
        """Test Change with an Icon object can round-trip."""
        icon = Icon(target_id="icon1", href="http://example.com/new.png")
        change = Change(objects=[icon])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[change],
        )
        nlc = NetworkLinkControl(update=update)

        parsed_nlc = NetworkLinkControl.from_string(nlc.to_string())

        assert parsed_nlc.update is not None
        assert len(parsed_nlc.update.operations) == 1
        obj = parsed_nlc.update.operations[0].objects[0]
        assert isinstance(obj, Icon)
        assert obj.target_id == "icon1"

    def test_change_with_simple_array_data_roundtrip(self) -> None:
        """Test Change with a gx:SimpleArrayData object can round-trip."""
        array_data = SimpleArrayData(
            target_id="cadence",
            name="cadence",
            data=["86", "103"],
        )
        change = Change(objects=[array_data])
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[change],
        )
        nlc = NetworkLinkControl(update=update)

        parsed_nlc = NetworkLinkControl.from_string(nlc.to_string())

        assert parsed_nlc.update is not None
        assert parsed_nlc.update.operations[0].objects == [array_data]

    def test_change_with_mixed_objects_preserves_document_order(self) -> None:
        """Test that parsing a Change with mixed types preserves document order."""
        doc = _change_kml(
            """<kml:Point targetId="p1">
        <kml:coordinates>1,2,3</kml:coordinates>
      </kml:Point>
      <kml:Style targetId="s1">
        <kml:IconStyle><kml:color>ff0000ff</kml:color></kml:IconStyle>
      </kml:Style>""",
        )

        nlc = NetworkLinkControl.from_string(doc)

        assert nlc.update is not None
        objects = nlc.update.operations[0].objects
        assert [type(obj) for obj in objects] == [Point, Style]

    def test_update_operations_preserve_document_order(self) -> None:
        """Test that Update.operations preserve document order on parsing."""
        doc = """
        <kml:NetworkLinkControl xmlns:kml="http://www.opengis.net/kml/2.2">
          <kml:Update>
            <kml:targetHref>http://example.com/target.kml</kml:targetHref>
            <kml:Delete><kml:Placemark targetId="p1"/></kml:Delete>
            <kml:Create><kml:Folder targetId="f1"/></kml:Create>
            <kml:Change>
              <kml:Placemark targetId="p2"><kml:name>x</kml:name></kml:Placemark>
            </kml:Change>
          </kml:Update>
        </kml:NetworkLinkControl>
        """

        nlc = NetworkLinkControl.from_string(doc)

        assert nlc.update is not None
        assert [type(op) for op in nlc.update.operations] == [Delete, Create, Change]

    def test_change_kml_parsing_invalid_altitude_mode_strict(self) -> None:
        """Test that an invalid nested enum value raises KMLParseError by default."""
        with pytest.raises(KMLParseError):
            NetworkLinkControl.from_string(_INVALID_ALTITUDE_MODE_CHANGE_KML)

    def test_change_kml_parsing_invalid_altitude_mode_relaxed(self) -> None:
        """Test that an invalid nested enum value is tolerated with strict=False."""
        nlc = NetworkLinkControl.from_string(
            _INVALID_ALTITUDE_MODE_CHANGE_KML,
            strict=False,
        )

        assert nlc.update is not None
        obj = nlc.update.operations[0].objects[0]
        assert isinstance(obj, Point)
        assert obj.target_id == "point123"

    def test_network_link_control_keeps_namespaces(self) -> None:
        """
        A NetworkLinkControl stays in the namespace and prefixes of its document.

        Otherwise users of KML 2.1 or custom namespaces get it rewritten or unreadable.
        """
        nlc = NetworkLinkControl(
            ns="{http://earth.google.com/kml/2.1}",
            name_spaces={"x": "http://example.com/x"},
        )

        assert nlc.ns == "{http://earth.google.com/kml/2.1}"
        assert nlc.name_spaces["x"] == "http://example.com/x"

    def test_network_link_control_keeps_custom_kwargs(self) -> None:
        """
        Extra data passed to a NetworkLinkControl is kept on the object.

        Otherwise users and extensions silently lose it.
        """
        nlc = NetworkLinkControl(custom="value")

        assert nlc.custom == "value"  # type: ignore[attr-defined]

    def test_network_link_control_repr_roundtrip(self) -> None:
        """
        The repr of a NetworkLinkControl recreates an equal object.

        Library users rely on this to debug or reproduce a document
        (see tests/repr_eq_test.py).
        """
        nlc = NetworkLinkControl(cookie="cookie", min_refresh_period=1.5)

        restored = eval(repr(nlc), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == nlc

    def test_update_without_namespace_stays_without_namespace(self) -> None:
        """
        An Update read from KML without a namespace is not moved into one.

        Otherwise writing it back uses a namespace the rest of the user's document
        does not (see docs/HISTORY.md).
        """
        update = Update.from_string(
            "<Update><targetHref>target.kml</targetHref></Update>",
            ns="",
        )

        assert update.ns == ""

    def test_update_keeps_custom_name_spaces(self) -> None:
        """
        A user's custom XML namespace prefixes are kept on an Update.

        Otherwise lookups and output that depend on them lose them.
        """
        update = Update(name_spaces={"ex": "http://example.com/ns"})

        assert update.name_spaces["ex"] == "http://example.com/ns"

    def test_update_keeps_extra_keyword_arguments(self) -> None:
        """
        Extra constructor arguments of an Update are not silently discarded.

        KML objects keep them for the user (see docs/HISTORY.md).
        """
        update = Update(custom="value")

        assert update.custom == "value"  # type: ignore[attr-defined]

    def test_update_repr(self) -> None:
        """
        A user can evaluate the repr of an Update to rebuild the same Update.

        Otherwise it, or a NetworkLinkControl holding it, cannot be reproduced
        (see docs/HISTORY.md).
        """
        placemark = Placemark(target_id="pm1", name="Updated Placemark")
        update = Update(
            target_href="http://example.com/target.kml",
            operations=[Change(objects=[placemark])],
        )

        restored = eval(repr(update), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == update

    def test_change_keeps_explicit_namespace(self) -> None:
        """
        An Update action keeps an explicit namespace.

        Otherwise KML without a namespace is written back in the default KML one.
        """
        change = Change(ns="")

        assert change.ns == ""

    def test_change_keeps_custom_name_spaces(self) -> None:
        """
        A user's custom namespace prefixes are kept on an Update action.

        Otherwise they are silently lost.
        """
        change = Change(name_spaces={"ex": "http://example.com/ns"})

        assert change.name_spaces["ex"] == "http://example.com/ns"

    def test_update_action_repr_round_trip(self) -> None:
        """
        The repr of an Update action evaluates back to an equal object.

        Otherwise a user copying it to rebuild a NetworkLinkControl update
        gets a SyntaxError.
        """
        create = Create(objects=[Folder(target_id="f1", name="New Folder")])

        restored = eval(repr(create), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == create

    def test_change_keeps_additional_keyword_arguments(self) -> None:
        """No business rule could be found for this behaviour."""
        change = Change(custom="value")

        assert change.custom == "value"  # type: ignore[attr-defined]

    def test_change_objects_error_names_the_rejected_type(self) -> None:
        """No business rule could be found for this behaviour."""
        with pytest.raises(TypeError, match="objects must be an iterable, got int"):
            Change(objects=123)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""


class TestLeptris(Leptris, TestStdLibrary):
    """Test with leptris."""
