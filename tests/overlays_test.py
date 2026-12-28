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

import contextlib
import datetime as dt

from pygeoif import geometry as geo

import fastkml
from fastkml import atom
from fastkml import data
from fastkml import enums
from fastkml import features
from fastkml import geometry
from fastkml import links
from fastkml import overlays
from fastkml import styles
from fastkml import times
from fastkml import views
from fastkml.enums import AltitudeMode
from fastkml.enums import Units
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestScreenOverlay(StdLibrary):
    def test_screen_overlay_from_string(self) -> None:
        """Create a ScreenOverlay object with all optional parameters."""
        doc = (
            '<ScreenOverlay xmlns="http://www.opengis.net/kml/2.2">'
            "<name>Simple crosshairs</name>"
            "<visibility>0</visibility>"
            "<description>This screen overlay uses fractional positioning to put the "
            "image in the exact center of the screen</description>"
            "<Icon>"
            "<href>http://developers.google.com/kml/images/crosshairs.png</href>"
            "</Icon>"
            '<overlayXY x="0.5" y="0.5" xunits="fraction" yunits="fraction"/>'
            '<screenXY x="0.5" y="0.5" xunits="fraction" yunits="fraction"/>'
            '<rotationXY x="0.5" y="0.5" xunits="fraction" yunits="fraction"/>'
            '<size x="0" y="0" xunits="pixels" yunits="pixels"/>'
            "<rotation>-45</rotation>"
            "</ScreenOverlay>"
        )

        screen_overlay = overlays.ScreenOverlay.from_string(doc)

        assert screen_overlay == overlays.ScreenOverlay(
            name="Simple crosshairs",
            visibility=False,
            description=(
                "This screen overlay uses fractional positioning to put the image "
                "in the exact center of the screen"
            ),
            icon=links.Icon(
                href="http://developers.google.com/kml/images/crosshairs.png",
            ),
            overlay_xy=overlays.OverlayXY(
                x=0.5,
                y=0.5,
                x_units=Units.fraction,
                y_units=Units.fraction,
            ),
            screen_xy=overlays.ScreenXY(
                x=0.5,
                y=0.5,
                x_units=Units.fraction,
                y_units=Units.fraction,
            ),
            rotation_xy=overlays.RotationXY(
                x=0.5,
                y=0.5,
                x_units=Units.fraction,
                y_units=Units.fraction,
            ),
            size=overlays.Size(
                x=0.0,
                y=0.0,
                x_units=Units.pixels,
                y_units=Units.pixels,
            ),
            rotation=-45,
        )
        with contextlib.suppress(TypeError):
            screen_overlay.validate()

    def test_screen_overlay_keeps_custom_namespaces(self) -> None:
        """
        A caller's custom KML namespace on a ScreenOverlay is honoured.

        Otherwise the element is written and parsed under the wrong namespace.
        """
        screen_overlay = overlays.ScreenOverlay(
            ns="{http://example.com/ns}",
            name_spaces={"ex": "{http://example.com/ns}"},
        )

        assert screen_overlay.ns == "{http://example.com/ns}"
        assert screen_overlay.name_spaces["ex"] == "{http://example.com/ns}"

    def test_screen_overlay_keeps_object_feature_and_overlay_arguments(self) -> None:
        """
        Metadata given to a ScreenOverlay must reach the written KML.

        Otherwise identity, attribution, timeline or styling are silently lost.
        """
        arguments = {
            "id": "overlay_1",
            "target_id": "target_1",
            "isopen": True,
            "atom_link": atom.Link(href="https://example.com"),
            "atom_author": atom.Author(name="Jane Doe"),
            "address": "1 Main Street",
            "phone_number": "+1 234 567",
            "snippet": features.Snippet(text="Short text"),
            "view": views.LookAt(latitude=1, longitude=2),
            "times": times.TimeStamp(
                timestamp=times.KmlDateTime(dt.date(2024, 1, 1)),
            ),
            "style_url": styles.StyleUrl(url="#style"),
            "styles": [styles.Style(id="style")],
            "region": views.Region(id="region"),
            "extended_data": data.ExtendedData(elements=[data.Data(name="k")]),
            "color": "ff0000ff",
        }

        screen_overlay = overlays.ScreenOverlay(**arguments)  # ty: ignore[invalid-argument-type]

        assert {name: getattr(screen_overlay, name) for name in arguments} == arguments

    def test_screen_overlay_repr_round_trip(self) -> None:
        """
        A user can evaluate a copied ScreenOverlay repr to rebuild the overlay.

        A malformed repr also breaks the repr of any document containing it.
        """
        overlay = overlays.ScreenOverlay(name="Logo")

        new_overlay = eval(repr(overlay), {}, {"fastkml": fastkml})  # noqa: S307

        assert new_overlay == overlay

    def test_overlay_xy_keeps_explicit_namespace(self) -> None:
        """
        An overlay point given an explicit namespace (even none) must keep it.

        Otherwise users get it written out under the wrong XML namespace.
        """
        overlay_xy = overlays.OverlayXY(ns="")

        assert overlay_xy.ns == ""

    def test_overlay_xy_uses_custom_name_spaces(self) -> None:
        """
        An overlay point honours the caller's namespace mapping.

        Otherwise a non-default KML namespace is written as the default one.
        """
        namespace = "{http://earth.google.com/kml/2.2}"

        overlay_xy = overlays.OverlayXY(name_spaces={"kml": namespace})

        assert overlay_xy.ns == namespace

    def test_overlay_xy_repr_round_trip(self) -> None:
        """
        A user can evaluate a copied OverlayXY repr to rebuild the point.

        A malformed repr breaks any containing overlay's too. Source: docs/HISTORY.md
        """
        overlay_xy = overlays.OverlayXY(x=0.5, y=0.5)

        new_overlay_xy = eval(  # noqa: S307
            repr(overlay_xy),
            {},
            {"fastkml": fastkml},
        )

        assert new_overlay_xy == overlay_xy

    def test_overlay_xy_keeps_extra_kwargs(self) -> None:
        """No business rule could be found for this behaviour."""
        overlay_xy = overlays.OverlayXY(custom="value")

        assert overlay_xy.custom == "value"  # type: ignore[attr-defined]

    def test_rotation_is_kept(self) -> None:
        """A rotated screen overlay must not be published unrotated."""
        assert overlays.ScreenOverlay(rotation=-45.0).rotation == -45.0


class TestGroundOverlay(StdLibrary):
    def test_default_to_string(self) -> None:
        g = overlays.GroundOverlay()

        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "</kml:GroundOverlay>",
        )
        assert g.to_string() == expected.to_string()

    def test_to_string(self) -> None:
        g = overlays.GroundOverlay()
        icon = links.Icon(href="http://example.com")
        g.icon = icon
        g.draw_order = 1
        g.color = "00010203"

        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:color>00010203</kml:color>"
            "<kml:drawOrder>1</kml:drawOrder>"
            "<kml:Icon>"
            "<kml:href>http://example.com</kml:href>"
            "</kml:Icon>"
            "</kml:GroundOverlay>",
        )

        assert g.to_string() == expected.to_string()

    def test_altitude_from_int(self) -> None:
        g = overlays.GroundOverlay()
        g.altitude = 123.0

        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:altitude>123</kml:altitude>"
            "</kml:GroundOverlay>",
        )

        assert g.to_string() == expected.to_string()

    def test_altitude_from_float(self) -> None:
        g = overlays.GroundOverlay()
        g.altitude = 123.4

        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:altitude>123.4</kml:altitude>"
            "</kml:GroundOverlay>",
        )

        assert g.to_string() == expected.to_string()

    def test_altitude_invalid(self) -> None:
        g = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:altitude> one two</kml:altitude>"
            "</kml:GroundOverlay>",
            strict=False,
        )

        assert g.altitude is None

    def test_draw_order_from_invalid(self) -> None:
        g = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:drawOrder>nan</kml:drawOrder>"
            "</kml:GroundOverlay>",
            strict=False,
        )

        assert g.draw_order is None

    def test_altitude_from_string(self) -> None:
        g = overlays.GroundOverlay(
            altitude=123.4,
            altitude_mode=AltitudeMode.clamp_to_ground,
        )

        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:altitude>123.4</kml:altitude>"
            "<kml:altitudeMode>clampToGround</kml:altitudeMode>"
            "</kml:GroundOverlay>",
        )

        assert g.to_string() == expected.to_string()

    def test_altitude_mode_absolute(self) -> None:
        g = overlays.GroundOverlay(altitude=123.4, altitude_mode=AltitudeMode.absolute)
        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:altitude>123.4</kml:altitude>"
            "<kml:altitudeMode>absolute</kml:altitudeMode>"
            "</kml:GroundOverlay>",
        )

        assert g.to_string() == expected.to_string()

    def test_latlonbox_no_rotation(self) -> None:
        llb = overlays.LatLonBox(
            ns="{http://www.opengis.net/kml/2.2}",
            north=10.0,
            south=20.0,
            east=30.0,
            west=40.0,
        )
        g = overlays.GroundOverlay(lat_lon_box=llb)

        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:LatLonBox>"
            "<kml:north>10</kml:north>"
            "<kml:south>20</kml:south>"
            "<kml:east>30</kml:east>"
            "<kml:west>40</kml:west>"
            "</kml:LatLonBox>"
            "</kml:GroundOverlay>",
        )

        assert g.to_string() == expected.to_string()

    def test_latlonbox_rotation(self) -> None:
        llb = overlays.LatLonBox(
            ns="{http://www.opengis.net/kml/2.2}",
            north=10.0,
            south=20.0,
            east=30.0,
            west=40.0,
            rotation=50.0,
        )
        g = overlays.GroundOverlay(lat_lon_box=llb)

        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:LatLonBox>"
            "<kml:north>10</kml:north>"
            "<kml:south>20</kml:south>"
            "<kml:east>30</kml:east>"
            "<kml:west>40</kml:west>"
            "<kml:rotation>50</kml:rotation>"
            "</kml:LatLonBox>"
            "</kml:GroundOverlay>",
        )

        assert g.to_string() == expected.to_string()

    def test_latlonbox_nswer(self) -> None:
        llb = overlays.LatLonBox(
            ns="{http://www.opengis.net/kml/2.2}",
            north=10.0,
            south=20.0,
            east=30.0,
            west=40.0,
            rotation=50.0,
        )
        g = overlays.GroundOverlay()
        g.lat_lon_box = llb
        expected = overlays.GroundOverlay.from_string(
            '<kml:GroundOverlay xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<kml:LatLonBox>"
            "<kml:north>10</kml:north>"
            "<kml:south>20</kml:south>"
            "<kml:east>30</kml:east>"
            "<kml:west>40</kml:west>"
            "<kml:rotation>50</kml:rotation>"
            "</kml:LatLonBox>"
            "</kml:GroundOverlay>",
        )

        assert g.to_string() == expected.to_string()

    def test_ground_overlay_keeps_constructor_arguments(self) -> None:
        """
        An author building a GroundOverlay in code keeps every value passed.

        Otherwise information is silently missing from the KML they publish.
        """
        names = "isopen atom_link atom_author snippet times style_url region"
        kept = {name: name for name in [*names.split(), "extended_data", "address"]}
        kept |= {"target_id": "t1", "phone_number": "555", "styles": ["style"]}  # ty: ignore[unsupported-operator]

        # pyrefly: ignore[bad-argument-type]
        g = overlays.GroundOverlay(ns="{urn:x}", name_spaces={"x": "{urn:x}"}, **kept)

        assert (g.ns, g.name_spaces["x"]) == ("{urn:x}", "{urn:x}")
        assert {name: getattr(g, name) for name in kept} == kept

    def test_overlays_keep_additional_kwargs(self) -> None:
        """
        Extension data on an overlay is not lost.

        Users who extend an overlay through the registry must be able to build
        and parse it, as with any other feature.
        """
        for cls in (
            overlays.GroundOverlay,
            overlays.PhotoOverlay,
            overlays.ScreenOverlay,
        ):
            assert cls(custom_attribute="value").custom_attribute == "value"

    def test_repr_round_trip(self) -> None:
        """
        A user can evaluate a copied GroundOverlay repr to rebuild the overlay.

        A malformed repr also breaks the repr of any document containing it.
        """
        overlay = overlays.GroundOverlay(name="Mount Etna")

        new_overlay = eval(repr(overlay), {}, {"fastkml": fastkml})  # noqa: S307

        assert new_overlay == overlay

    def test_latlonbox_keeps_name_spaces(self) -> None:
        """Users with their own namespaces keep the prefixes set on a LatLonBox."""
        llb = overlays.LatLonBox(name_spaces={"x": "http://example.com/x"})

        assert llb.name_spaces["x"] == "http://example.com/x"

    def test_latlonbox_keeps_id_and_target_id(self) -> None:
        """
        Without id and targetId a LatLonBox cannot be targeted in an <Update>.

        Source: fastkml/kml_base.py
        """
        llb = overlays.LatLonBox(id="box-1", target_id="box-0")

        assert llb.id == "box-1"
        assert llb.target_id == "box-0"

    def test_latlonbox_keeps_additional_kwargs(self) -> None:
        """A caller's extra data on a KML object is kept, not silently dropped."""
        llb = overlays.LatLonBox(custom="value")

        assert llb.custom == "value"

    def test_latlonbox_repr_round_trip(self) -> None:
        """
        A user can rebuild an overlay's bounding box from the LatLonBox repr.

        Source: docs/HISTORY.md
        """
        llb = overlays.LatLonBox(north=10.0, south=20.0, east=30.0, west=40.0)

        restored = eval(repr(llb), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == llb

    def test_explicit_namespace_and_altitude_mode_are_kept(self) -> None:
        """An author's namespace and altitude mode must reach the published KML."""
        ns = "{http://earth.google.com/kml/2.1}"

        overlay = overlays.GroundOverlay(altitude_mode=AltitudeMode.absolute)
        box = overlays.LatLonBox(ns=ns)

        assert overlay.altitude_mode == AltitudeMode.absolute
        assert box.ns == ns


class TestPhotoOverlay(StdLibrary):
    def test_create_photo_overlay_with_all_optional_parameters(self) -> None:
        """Create a PhotoOverlay object with all optional parameters."""
        photo_overlay = overlays.PhotoOverlay(
            id="photo_overlay_1",
            name="Photo Overlay",
            visibility=True,
            description="This is a photo overlay",
            icon=links.Icon(href="https://example.com/photo.jpg"),
            view=views.LookAt(
                longitude=-122.0822035425683,
                latitude=37.42228990140251,
                altitude=0,
                heading=0,
                tilt=0,
                range=1000,
                altitude_mode=AltitudeMode.clamp_to_ground,
            ),
            point=geometry.Point(
                id="point_1",
                geometry=geo.Point(-122.0822035425683, 37.42228990140251, 0),
            ),
            shape=enums.Shape.rectangle,
            rotation=0,
            view_volume=overlays.ViewVolume(
                left_fov=-60,
                right_fov=60,
                bottom_fov=-45,
                top_fov=45,
                near=1,
            ),
            image_pyramid=overlays.ImagePyramid(
                tile_size=256,
                max_width=2048,
                max_height=2048,
                grid_origin=enums.GridOrigin.lower_left,
            ),
        )
        assert photo_overlay.id == "photo_overlay_1"
        assert photo_overlay.name == "Photo Overlay"
        assert photo_overlay.visibility
        assert photo_overlay.description == "This is a photo overlay"
        assert photo_overlay.shape == enums.Shape.rectangle
        assert photo_overlay.rotation == 0
        assert photo_overlay.view_volume.__bool__() is True
        assert bool(photo_overlay.view_volume)
        assert bool(photo_overlay.image_pyramid)

    def test_read_photo_overlay(self) -> None:
        """Read a PhotoOverlay object from a KML file."""
        doc = (
            '<kml:PhotoOverlay xmlns:kml="http://www.opengis.net/kml/2.2" '
            'id="photo_overlay_1"><kml:name>Photo Overlay</kml:name>'
            "<kml:visibility>1</kml:visibility>"
            "<kml:description>This is a photo overlay</kml:description>"
            "<kml:LookAt><kml:longitude>-122.0822035425683</kml:longitude>"
            "<kml:latitude>37.42228990140251</kml:latitude>"
            "<kml:altitude>0</kml:altitude><kml:heading>0</kml:heading>"
            "<kml:tilt>0</kml:tilt><kml:altitudeMode>clampToGround</kml:altitudeMode>"
            "<kml:range>1000</kml:range></kml:LookAt>"
            "<kml:Icon><kml:href>https://example.com/photo.jpg</kml:href></kml:Icon>"
            "<kml:rotation>0</kml:rotation>"
            "<kml:ViewVolume><kml:leftFov>-60</kml:leftFov>"
            "<kml:rightFov>60</kml:rightFov><kml:bottomFov>-45</kml:bottomFov>"
            "<kml:topFov>45</kml:topFov><kml:near>1</kml:near>"
            "</kml:ViewVolume><kml:ImagePyramid><kml:tileSize>256</kml:tileSize>"
            "<kml:maxWidth>2048</kml:maxWidth><kml:maxHeight>2048</kml:maxHeight>"
            "<kml:gridOrigin>lowerLeft</kml:gridOrigin></kml:ImagePyramid>"
            '<kml:Point id="point_1">'
            "<kml:coordinates>-122.082204,37.422290,0.000000</kml:coordinates>"
            "</kml:Point><kml:shape>rectangle</kml:shape></kml:PhotoOverlay>"
        )

        p_overlay = overlays.PhotoOverlay.from_string(doc)

        assert p_overlay.id == "photo_overlay_1"
        assert p_overlay.name == "Photo Overlay"
        assert p_overlay.visibility
        assert p_overlay.description == "This is a photo overlay"
        assert p_overlay.shape == enums.Shape.rectangle
        assert p_overlay.rotation == 0
        assert isinstance(p_overlay.view, views.LookAt)
        assert p_overlay.view.longitude == -122.0822035425683
        assert p_overlay.view.latitude == 37.42228990140251
        assert p_overlay.view.altitude == 0
        assert p_overlay.view.heading == 0
        assert p_overlay.view.tilt == 0
        assert p_overlay.view.range == 1000
        assert p_overlay.view.altitude_mode == AltitudeMode.clamp_to_ground
        assert p_overlay.icon is not None
        assert p_overlay.icon.href == "https://example.com/photo.jpg"
        assert p_overlay.view_volume is not None
        assert p_overlay.view_volume.left_fov == -60
        assert p_overlay.view_volume.right_fov == 60
        assert p_overlay.view_volume.bottom_fov == -45
        assert p_overlay.view_volume.top_fov == 45
        assert p_overlay.view_volume.near == 1
        assert p_overlay.image_pyramid is not None
        assert p_overlay.image_pyramid.tile_size == 256
        assert p_overlay.image_pyramid.max_width == 2048
        assert p_overlay.image_pyramid.max_height == 2048
        assert p_overlay.image_pyramid.grid_origin == enums.GridOrigin.lower_left
        assert p_overlay.point is not None
        assert p_overlay.point.id == "point_1"
        assert p_overlay.point.geometry is not None
        assert p_overlay.point.geometry.x == -122.082204
        assert p_overlay.point.geometry.y == 37.422290
        assert p_overlay.point.geometry.z == 0

    def test_camera_altitude_int(self) -> None:
        po = overlays.PhotoOverlay(view=views.Camera())
        po.view.altitude = 123
        assert po.view is not None
        assert po.view.altitude == 123

    def test_camera_altitude_float(self) -> None:
        po = overlays.PhotoOverlay(view=views.Camera())
        po.view.altitude = 123.4
        assert po.view is not None
        assert po.view.altitude == 123.4

    def test_camera_altitude_string(self) -> None:
        po = overlays.PhotoOverlay(view=views.Camera())
        po.view.altitude = 123
        assert po.view is not None
        assert po.view.altitude == 123

    def test_camera_altitude_none(self) -> None:
        po = overlays.PhotoOverlay(view=views.Camera())
        po.view.altitude = 123
        assert po.view is not None
        assert po.view.altitude == 123
        po.view.altitude = None
        assert po.view is not None
        assert po.view.altitude is None

    def test_camera_altitude_mode_default(self) -> None:
        po = overlays.PhotoOverlay(view=views.Camera())
        assert po.view is not None
        assert po.view.altitude_mode is None

    def test_camera_altitude_mode_clamp(self) -> None:
        po = overlays.PhotoOverlay(view=views.Camera())
        po.view.altitude_mode = AltitudeMode("clampToGround")
        assert po.view is not None
        assert po.view.altitude_mode == AltitudeMode("clampToGround")

    def test_camera_altitude_mode_absolute(self) -> None:
        po = overlays.PhotoOverlay(view=views.Camera())
        po.view.altitude_mode = AltitudeMode("absolute")
        assert po.view is not None
        assert po.view.altitude_mode == AltitudeMode("absolute")

    def test_camera_initialization(self) -> None:
        po = overlays.PhotoOverlay(view=views.Camera())
        po.view = views.Camera(
            longitude=10,
            latitude=20,
            altitude=30,
            heading=40,
            tilt=50,
            roll=60,
        )
        assert po.view.longitude == 10
        assert po.view.latitude == 20
        assert po.view.altitude == 30
        assert po.view.heading == 40
        assert po.view.tilt == 50
        assert po.view.roll == 60

    def test_image_pyramid_without_max_height_is_false(self) -> None:
        """
        An ImagePyramid lacking the image width or height is incomplete.

        Written into a PhotoOverlay it gives viewers an unusable tiling description.
        """
        image_pyramid = overlays.ImagePyramid(max_width=2048)

        assert not image_pyramid

    def test_image_pyramid_keeps_base_object_arguments(self) -> None:
        """
        Namespace, ids and extra content of an ImagePyramid survive rewriting.

        Otherwise they are lost or misaddressed. Source: fastkml/kml_base.py
        """
        image_pyramid = overlays.ImagePyramid(
            ns="{urn:custom}",
            name_spaces={"custom": "{urn:custom}"},
            id="pyramid_1",
            target_id="target_1",
            custom_attribute="custom",
        )

        assert image_pyramid.ns == "{urn:custom}"
        assert image_pyramid.name_spaces["custom"] == "{urn:custom}"
        assert image_pyramid.id == "pyramid_1"
        assert image_pyramid.target_id == "target_1"
        assert image_pyramid.custom_attribute == "custom"

    def test_image_pyramid_repr_round_trip(self) -> None:
        """
        A copied ImagePyramid repr must rebuild an equal object for debugging.

        Source: tests/repr_eq_test.py
        """
        image_pyramid = overlays.ImagePyramid(
            tile_size=256,
            max_width=1024,
            max_height=768,
        )

        new_pyramid = eval(  # noqa: S307
            repr(image_pyramid),
            {},
            {"fastkml": fastkml},
        )

        assert new_pyramid == image_pyramid

    def test_photo_overlay_keeps_custom_namespaces(self) -> None:
        """
        A caller's custom KML namespace on a PhotoOverlay is honoured.

        Otherwise the element is written and parsed under the wrong namespace.
        """
        photo_overlay = overlays.PhotoOverlay(
            ns="{http://example.com/ns}",
            name_spaces={"ex": "{http://example.com/ns}"},
        )

        assert photo_overlay.ns == "{http://example.com/ns}"
        assert photo_overlay.name_spaces["ex"] == "{http://example.com/ns}"

    def test_photo_overlay_keeps_feature_and_overlay_arguments(self) -> None:
        """
        Metadata given to a PhotoOverlay must reach the written KML.

        Otherwise attribution, timeline, styling or stacking are silently lost.
        """
        atom_link = atom.Link(href="https://example.com")
        atom_author = atom.Author(name="Jane Doe")
        snippet = features.Snippet(text="Short text")
        time_stamp = times.TimeStamp(
            timestamp=times.KmlDateTime(dt.date(2020, 1, 1)),
        )
        style_url = styles.StyleUrl(url="#style")
        style = styles.Style(id="style")
        region = views.Region(id="region")
        extended_data = data.ExtendedData(elements=[data.Data(name="k", value="v")])

        photo_overlay = overlays.PhotoOverlay(
            isopen=True,
            atom_link=atom_link,
            atom_author=atom_author,
            address="1 Main Street",
            phone_number="+1 234 567",
            snippet=snippet,
            times=time_stamp,
            style_url=style_url,
            styles=[style],
            region=region,
            extended_data=extended_data,
            color="ff0000ff",
            draw_order=3,
        )

        assert photo_overlay.isopen is True
        assert photo_overlay.atom_link == atom_link
        assert photo_overlay.atom_author == atom_author
        assert photo_overlay.address == "1 Main Street"
        assert photo_overlay.phone_number == "+1 234 567"
        assert photo_overlay.snippet == snippet
        assert photo_overlay.times == time_stamp
        assert photo_overlay.style_url == style_url
        assert photo_overlay.styles == [style]
        assert photo_overlay.region == region
        assert photo_overlay.extended_data == extended_data
        assert photo_overlay.color == "ff0000ff"
        assert photo_overlay.draw_order == 3

    def test_photo_overlay_repr_round_trip(self) -> None:
        """
        A user can evaluate a copied PhotoOverlay repr to rebuild the overlay.

        A malformed repr breaks any containing document's. Source: tests/repr_eq_test.py
        """
        overlay = overlays.PhotoOverlay(name="Panorama", rotation=17.5)

        new_overlay = eval(repr(overlay), {}, {"fastkml": fastkml})  # noqa: S307

        assert new_overlay == overlay

    def test_view_volume_keeps_base_object_arguments(self) -> None:
        """
        Namespace, ids and extra content of a ViewVolume survive rewriting.

        Otherwise they are lost or misaddressed. Source: fastkml/kml_base.py
        """
        view_volume = overlays.ViewVolume(
            ns="{urn:custom}",
            name_spaces={"custom": "{urn:custom}"},
            id="volume_1",
            target_id="target_1",
            custom_attribute="custom",
        )

        assert view_volume.ns == "{urn:custom}"
        assert view_volume.name_spaces["custom"] == "{urn:custom}"
        assert view_volume.id == "volume_1"
        assert view_volume.target_id == "target_1"
        assert view_volume.custom_attribute == "custom"

    def test_view_volume_repr_round_trip(self) -> None:
        """
        A user can evaluate a copied ViewVolume repr to rebuild the camera view.

        A malformed repr also breaks the repr of any PhotoOverlay containing it.
        """
        view_volume = overlays.ViewVolume(
            left_fov=-60.0,
            right_fov=60.0,
            bottom_fov=-45.0,
            top_fov=45.0,
            near=10.0,
        )

        restored = eval(repr(view_volume), {}, {"fastkml": fastkml})  # noqa: S307

        assert restored == view_volume


class TestScreenOverlayLxml(Lxml, TestScreenOverlay):
    """Test with lxml."""


class TestScreenOverlayPyuppsala(Pyuppsala, TestScreenOverlay):
    """Test with pyuppsala."""


class TestGroundOverlayLxml(Lxml, TestGroundOverlay):
    """Test with lxml."""


class TestGroundOverlayPyuppsala(Pyuppsala, TestGroundOverlay):
    """Test with pyuppsala."""


class TestPhotoOverlayLxml(Lxml, TestPhotoOverlay):
    """Test with lxml."""


class TestPhotoOverlayPyuppsala(Pyuppsala, TestPhotoOverlay):
    """Test with pyuppsala."""


class TestScreenOverlayLeptris(Leptris, TestScreenOverlay):
    """Test with leptris."""


class TestGroundOverlayLeptris(Leptris, TestGroundOverlay):
    """Test with leptris."""


class TestPhotoOverlayLeptris(Leptris, TestPhotoOverlay):
    """Test with leptris."""
