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
"""Test altitude_mode in geometry equality and repr."""

from datetime import date
from typing import Any

import pygeoif.geometry as geo
import pytest

import fastkml
from fastkml.enums import AltitudeMode
from fastkml.enums import Verbosity
from fastkml.geometry import InnerBoundaryIs
from fastkml.geometry import LinearRing
from fastkml.geometry import LineString
from fastkml.geometry import MultiGeometry
from fastkml.geometry import Point
from fastkml.geometry import Polygon
from fastkml.gx import MultiTrack
from fastkml.gx import Track
from fastkml.gx import TrackItem
from fastkml.model import Model
from fastkml.overlays import GroundOverlay
from fastkml.times import KmlDateTime
from fastkml.views import Camera
from fastkml.views import LatLonAltBox
from fastkml.views import LookAt
from tests.base import StdLibrary

eval_locals = {
    "Point": geo.Point,
    "Polygon": geo.Polygon,
    "LineString": geo.LineString,
    "LinearRing": geo.LinearRing,
    "fastkml": fastkml,
}

GEOMETRIES = [
    pytest.param(Point, geo.Point(0, 0), id="Point"),
    pytest.param(LineString, geo.LineString(((0, 0), (1, 1))), id="LineString"),
    pytest.param(
        LinearRing,
        geo.LinearRing(((0, 0), (1, 0), (1, 1), (0, 0))),
        id="LinearRing",
    ),
    pytest.param(
        Polygon,
        geo.Polygon(((0, 0), (1, 0), (1, 1), (0, 0))),
        id="Polygon",
    ),
]


def _defaults(cls: Any) -> dict[str, Any]:
    """Return the explicit KML default of each rendering option of a geometry."""
    defaults: dict[str, Any] = {
        "extrude": False,
        "altitude_mode": AltitudeMode.clamp_to_ground,
    }
    if cls is not Point:
        defaults["tessellate"] = False
    return defaults


@pytest.mark.parametrize(
    "cls",
    [
        Point,
        LineString,
        LinearRing,
        Polygon,
        Track,
        MultiTrack,
        Camera,
        LookAt,
        LatLonAltBox,
        GroundOverlay,
        Model,
    ],
)
def test_altitude_mode_constructor(cls: Any) -> None:
    """Convert KML values on construction, before writing the object."""
    obj = cls(altitude_mode="relativeToGround")
    assert obj.altitude_mode is AltitudeMode.relative_to_ground
    assert (
        obj.to_string()
        == cls(altitude_mode=AltitudeMode.relative_to_ground).to_string()
    )
    assert cls(altitude_mode=None).altitude_mode is None
    with pytest.raises(ValueError, match="Unknown value 'unknown'"):
        cls(altitude_mode="unknown")


def test_empty_multi_geometry_validates_altitude_mode() -> None:
    """An empty collection has no child constructor to validate the mode."""
    with pytest.raises(ValueError, match="unknown"):
        MultiGeometry(geometry=geo.MultiPoint(()), altitude_mode="unknown")


@pytest.mark.parametrize(
    ("cls", "argument", "item"),
    [
        (
            Track,
            "track_items",
            TrackItem(when=KmlDateTime(dt=date(2020, 1, 1)), coord=None),
        ),
        (MultiTrack, "tracks", Track()),
        (Polygon, "inner_boundaries", InnerBoundaryIs()),
        (MultiGeometry, "kml_geometries", Point()),
    ],
)
def test_invalid_altitude_mode_preserves_input(
    cls: Any,
    argument: str,
    item: Any,
) -> None:
    """The caller can retry with the same iterator after fixing the mode."""
    items = iter([item])
    with pytest.raises(ValueError, match="unknown"):
        cls(altitude_mode="unknown", **{argument: items})
    assert list(items) == [item]


class TestAltitudeMode(StdLibrary):
    """Test that the altitude mode is compared and written in the repr."""

    @pytest.mark.parametrize(("cls", "geometry"), GEOMETRIES)
    @pytest.mark.parametrize("altitude_mode", [AltitudeMode.absolute, "absolute"])
    def test_repr_with_altitude_mode_can_be_evaluated(
        self,
        cls: Any,
        geometry: Any,
        altitude_mode: AltitudeMode | str,
    ) -> None:
        """The repr uses the enum for both enum and string inputs."""
        original = cls(geometry=geometry, altitude_mode=altitude_mode)

        assert "altitude_mode=fastkml.enums.AltitudeMode.absolute" in repr(original)

        restored = eval(repr(original), {}, eval_locals)  # noqa: S307

        assert restored == original
        assert repr(restored) == repr(original)

    @pytest.mark.parametrize(("cls", "geometry"), GEOMETRIES)
    def test_repr_with_an_assigned_string_altitude_mode(
        self,
        cls: Any,
        geometry: Any,
    ) -> None:
        """A string assigned after construction is quoted in the repr."""
        original = cls(geometry=geometry)
        original.altitude_mode = "absolute"

        assert "altitude_mode='absolute'" in repr(original)

        restored = eval(repr(original), {}, eval_locals)  # noqa: S307

        assert restored.altitude_mode is AltitudeMode.absolute
        assert restored == cls(geometry=geometry, altitude_mode=AltitudeMode.absolute)

    @pytest.mark.parametrize(("cls", "geometry"), GEOMETRIES)
    def test_repr_without_altitude_mode_can_be_evaluated(
        self,
        cls: Any,
        geometry: Any,
    ) -> None:
        """A geometry without an altitude mode still has a None in its repr."""
        original = cls(geometry=geometry)

        assert "altitude_mode=None" in repr(original)

        restored = eval(repr(original), {}, eval_locals)  # noqa: S307

        assert restored == original

    @pytest.mark.parametrize(("cls", "geometry"), GEOMETRIES)
    def test_equality_compares_altitude_mode(
        self,
        cls: Any,
        geometry: Any,
    ) -> None:
        """Geometries which differ only in their altitude mode are not equal."""
        absolute = cls(geometry=geometry, altitude_mode=AltitudeMode.absolute)
        relative = cls(
            geometry=geometry,
            altitude_mode=AltitudeMode.relative_to_ground,
        )
        without = cls(geometry=geometry)

        assert absolute != relative
        assert absolute != without
        assert absolute == cls(
            geometry=geometry,
            altitude_mode=AltitudeMode.absolute,
        )
        assert without == cls(geometry=geometry)

    @pytest.mark.parametrize(("cls", "geometry"), GEOMETRIES)
    def test_extra_keyword_attributes_compare_in_both_directions(
        self,
        cls: Any,
        geometry: Any,
    ) -> None:
        """An extra keyword attribute makes two geometries unequal either way."""
        with_extra = cls(geometry=geometry, custom="x")
        without_extra = cls(geometry=geometry)

        assert with_extra != without_extra
        assert without_extra != with_extra
        assert with_extra == cls(geometry=geometry, custom="x")

    @pytest.mark.parametrize(("cls", "geometry"), GEOMETRIES)
    def test_unset_equals_the_kml_defaults(
        self,
        cls: Any,
        geometry: Any,
    ) -> None:
        """An unset rendering option equals its explicit KML default."""
        unset = cls(geometry=geometry)

        assert unset == cls(geometry=geometry, **_defaults(cls))
        assert cls(geometry=geometry, **_defaults(cls)) == unset

    @pytest.mark.parametrize(("cls", "geometry"), GEOMETRIES)
    def test_unset_and_defaults_write_the_same_output(
        self,
        cls: Any,
        geometry: Any,
    ) -> None:
        """Terse and verbose output does not tell unset from the default."""
        unset = cls(geometry=geometry)
        defaults = cls(geometry=geometry, **_defaults(cls))

        for verbosity in (Verbosity.terse, Verbosity.verbose):
            assert unset.to_string(verbosity=verbosity) == defaults.to_string(
                verbosity=verbosity,
            )


class TestTrackAltitudeMode(StdLibrary):
    """Test that Track and MultiTrack treat an unset altitude mode as the default."""

    @pytest.mark.parametrize("cls", [Track, MultiTrack])
    def test_unset_equals_the_kml_default(self, cls: Any) -> None:
        """A track without an altitude mode equals one with clampToGround."""
        assert cls() == cls(altitude_mode=AltitudeMode.clamp_to_ground)
        assert cls(altitude_mode=AltitudeMode.clamp_to_ground) == cls()

    def test_track_and_multitrack_are_not_equal(self) -> None:
        """A Track never equals a MultiTrack, even when both are empty."""
        assert Track() != MultiTrack()
        assert MultiTrack() != Track()

    @pytest.mark.parametrize("cls", [Track, MultiTrack])
    def test_equality_compares_altitude_mode(self, cls: Any) -> None:
        """A track with another altitude mode is not equal."""
        assert cls() != cls(altitude_mode=AltitudeMode.absolute)
        assert cls(altitude_mode=AltitudeMode.absolute) == cls(
            altitude_mode=AltitudeMode.absolute,
        )
