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
"""Test the angles of a gx:Track."""

import datetime as dt

import pygeoif.geometry as geo

from fastkml.gx import Angle
from fastkml.gx import Track
from fastkml.gx import TrackItem
from fastkml.times import KmlDateTime
from tests.base import StdLibrary


class TestTrackAngles(StdLibrary):
    """Test Track.angles."""

    def test_angles_keep_their_position_when_an_item_has_none(self) -> None:
        """A missing angle must not move the other angles to earlier positions."""
        whens = [
            KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC)),
            KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 1, tzinfo=dt.UTC)),
        ]
        track_items = [
            TrackItem(when=whens[0], coord=geo.Point(1, 2), angle=None),
            TrackItem(when=whens[1], coord=geo.Point(3, 4), angle=Angle(5, 5, 5)),
        ]
        track = Track(track_items=track_items)

        assert track.angles == ((0.0, 0.0, 0.0), (5.0, 5.0, 5.0))

        copy = Track(whens=track.whens, coords=track.coords, angles=track.angles)

        assert [item.angle for item in copy.track_items] == [Angle(), Angle(5, 5, 5)]

    def test_angles_are_empty_without_any_angle(self) -> None:
        """A track without any angle keeps reporting no angles."""
        track_items = [
            TrackItem(
                when=KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC)),
                coord=geo.Point(1, 2),
            ),
        ]
        track = Track(track_items=track_items)

        assert track.angles == ()
