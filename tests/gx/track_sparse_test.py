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
"""Test that a gx:Track keeps sparse data."""

import datetime as dt
from collections.abc import Callable
from typing import TYPE_CHECKING
from typing import cast

import pygeoif.geometry as geo
import pytest

import fastkml
from fastkml.exceptions import KMLParseError
from fastkml.geometry import MultiGeometry
from fastkml.gx import Angle
from fastkml.gx import MultiTrack
from fastkml.gx import Track
from fastkml.gx import TrackItem
from fastkml.times import KmlDateTime
from tests.base import StdLibrary

if TYPE_CHECKING:
    from pygeoif.types import PointType

WHENS = tuple(
    KmlDateTime(dt.datetime(2020, 1, day, tzinfo=dt.UTC)) for day in (1, 2, 3)
)

SPARSE = """
<gx:Track xmlns="http://www.opengis.net/kml/2.2"
  xmlns:gx="http://www.google.com/kml/ext/2.2">
  <when>2020-01-01T00:00:00Z</when>
  <when>2020-01-02T00:00:00Z</when>
  <when>2020-01-03T00:00:00Z</when>
  <gx:coord>1 2 3</gx:coord>
  <gx:coord/>
  <gx:coord>4 5 6</gx:coord>
  <gx:angles/>
  <gx:angles>7 8 9</gx:angles>
  <gx:angles/>
</gx:Track>
"""


def _in_multi(track: Track) -> MultiGeometry:
    return MultiGeometry(kml_geometries=[track])


def _in_nested_multi(track: Track) -> MultiGeometry:
    return MultiGeometry(kml_geometries=[_in_multi(track)])


def _in_multi_track(track: Track) -> MultiGeometry:
    return MultiGeometry(kml_geometries=[MultiTrack(tracks=[track])])


class TestSparseTrack(StdLibrary):
    def test_parse_keeps_missing_values(self) -> None:
        track = Track.from_string(SPARSE)

        assert track.whens == WHENS
        assert track.coords == ((1, 2, 3), None, (4, 5, 6))
        assert track.angles == (None, (7, 8, 9), None)
        assert track.geometry == geo.LineString([(1, 2, 3), (4, 5, 6)])

    def test_round_trip_keeps_empty_elements(self) -> None:
        track = Track.from_string(SPARSE)

        written = track.to_string()

        assert Track.from_string(written) == track
        element = track.etree_element()
        assert [child.text for child in element if child.tag.endswith("coord")] == [
            "1.0 2.0 3.0",
            None,
            "4.0 5.0 6.0",
        ]
        assert [child.text for child in element if child.tag.endswith("angles")] == [
            None,
            "7.0 8.0 9.0",
            None,
        ]

    def test_rebuild_from_properties(self) -> None:
        track = Track.from_string(SPARSE)

        copy = Track(whens=track.whens, coords=track.coords, angles=track.angles)

        assert copy.track_items == track.track_items

    def test_no_angles_are_written_without_any_angle(self) -> None:
        track = Track(whens=WHENS[:1], coords=[(1, 2)])

        assert track.angles == (None,)
        assert track.track_items == [TrackItem(WHENS[0], geo.Point(1, 2))]
        assert "angles" not in track.to_string()

    def test_angles_without_positions_are_an_error(self) -> None:
        doc = """
        <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2">
          <gx:angles>1 2 3</gx:angles>
        </gx:Track>
        """

        with pytest.raises(KMLParseError, match="equal numbers of when and angles"):
            Track.from_string(doc)
        assert not Track.from_string(doc, strict=False)

    def test_angles_with_track_items_are_rejected(self) -> None:
        """Otherwise the angles would be silently discarded."""
        items = [TrackItem(WHENS[0], geo.Point(1, 2))]

        with pytest.raises(ValueError, match="Cannot specify both track_items"):
            Track(track_items=items, angles=[(1, 0, 0)])

    def test_empty_whens_are_reported_once(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Each report holds the whole track, so one per element grows too fast."""
        doc = """
        <gx:Track xmlns="http://www.opengis.net/kml/2.2"
          xmlns:gx="http://www.google.com/kml/ext/2.2">
          <when/>
          <when/>
          <when>2020-01-01T00:00:00Z</when>
          <gx:coord>1 1</gx:coord>
          <gx:coord>2 2</gx:coord>
          <gx:coord>3 3</gx:coord>
        </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert track.coords == ((3, 3),)
        assert [record.getMessage()[:10] for record in caplog.records] == [
            "Empty when",
        ]

    def test_shorter_angles_are_rejected(self) -> None:
        with pytest.raises(ValueError, match="Cannot match 2 whens to 1 angles"):
            Track(whens=WHENS[:2], coords=[(1, 2), (3, 4)], angles=[(5, 0)])

    @pytest.mark.parametrize("angle", [(), (float("nan"), 0, 0)])
    def test_angle_without_data_is_missing(self, angle: tuple[float, ...]) -> None:
        """Callers may pass tuples which the type does not allow."""
        angles = [cast("PointType", angle), cast("PointType", (5,))]

        track = Track(whens=WHENS[:2], coords=[(1, 2), (3, 4)], angles=angles)

        assert track.angles == (None, (5, 0, 0))
        assert Track.from_string(track.to_string()) == track

    def test_nan_angle_of_a_track_item_is_missing(self) -> None:
        item = TrackItem(WHENS[0], geo.Point(1, 2), Angle(float("nan")))

        track = Track(track_items=[item])

        assert track.angles == (None,)

    def test_empty_coord_tuple_is_missing(self) -> None:
        coords = [(1, 2), cast("PointType", ())]

        track = Track(whens=WHENS[:2], coords=coords)

        assert track.coords == ((1, 2), None)

    def test_track_without_any_coord_is_kept(self) -> None:
        track = Track(track_items=[TrackItem(WHENS[0], None)])

        assert track
        assert not track.geometry
        assert Track.from_string(track.to_string()) == track

    def test_empty_point_is_a_missing_coord(self) -> None:
        item = TrackItem(WHENS[0], geo.Point(float("nan"), float("nan")))

        track = Track(track_items=[item])

        assert track.track_items == [TrackItem(WHENS[0], None)]
        assert Track.from_string(track.to_string()) == track

    @pytest.mark.parametrize("wrap", [_in_multi, _in_nested_multi, _in_multi_track])
    def test_track_without_any_coord_is_written_in_a_multigeometry(
        self,
        wrap: Callable[[Track], MultiGeometry],
    ) -> None:
        track = Track(track_items=[TrackItem(WHENS[0], None)])
        placemark = fastkml.Placemark(kml_geometry=wrap(track))

        parsed = fastkml.Placemark.from_string(placemark.to_string())

        assert parsed == placemark
