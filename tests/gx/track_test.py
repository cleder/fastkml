# Copyright (C) 2021  Christian Ledermann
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

"""Test the gx classes."""

import datetime as dt
from typing import cast

import pygeoif.geometry as geo
import pytest
from dateutil.tz import tzoffset
from dateutil.tz import tzutc
from pygeoif.types import PointType

import fastkml
from fastkml.data import Data
from fastkml.data import ExtendedData
from fastkml.data import SchemaData
from fastkml.enums import AltitudeMode
from fastkml.exceptions import KMLParseError
from fastkml.features import Placemark
from fastkml.gx import Angle
from fastkml.gx import MultiTrack
from fastkml.gx import Track
from fastkml.gx import TrackItem
from fastkml.gx.data import SimpleArrayData
from fastkml.times import KmlDateTime
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


def _heartrate(*values: str) -> ExtendedData:
    """Create extended data with one array."""
    array = SimpleArrayData(name="heartrate", data=list(values))
    return ExtendedData(
        elements=[SchemaData(schema_url="#schema", array_data=[array])],
    )


class TestGetGxGeometry(StdLibrary):
    def test_track(self) -> None:
        doc = """<gx:Track xmlns:kml="http://www.opengis.net/kml/2.2"
                xmlns:gx="http://www.google.com/kml/ext/2.2">
            <when>2020-01-01T00:00:00Z</when>
            <when>2020-01-01T00:10:00Z</when>
            <gx:coord>0.000000 0.000000</gx:coord>
            <gx:coord>1.000000 1.000000</gx:coord>
        </gx:Track>"""
        g = Track.from_string(doc, ns="")

        assert g.geometry
        assert g.geometry.__geo_interface__ == {
            "type": "LineString",
            "bbox": (0.0, 0.0, 1.0, 1.0),
            "coordinates": ((0.0, 0.0), (1.0, 1.0)),
        }

    def test_track_etree_element(self) -> None:
        g = Track()

        g.etree_element()

        assert g.track_items == []

    def test_multitrack(self) -> None:
        doc = """
        <gx:MultiTrack xmlns:kml="http://www.opengis.net/kml/2.2"
            xmlns:gx="http://www.google.com/kml/ext/2.2">
          <gx:Track>
            <kml:when>2020-01-01T00:00:00+00:00</kml:when>
            <kml:when>2020-01-01T00:10:00+00:00</kml:when>
            <gx:coord>0.000000 0.000000</gx:coord>
            <gx:coord>1.000000 0.000000</gx:coord>
          </gx:Track>
          <gx:Track>
            <kml:when>2020-01-01T00:10:00+00:00</kml:when>
            <kml:when>2020-01-01T00:20:00+00:00</kml:when>
            <gx:coord>0.000000 1.000000</gx:coord>
            <gx:coord>1.000000 1.000000</gx:coord>
          </gx:Track>
        </gx:MultiTrack>
        """

        mt = MultiTrack.from_string(doc)

        assert mt.geometry == geo.MultiLineString(
            (((0.0, 0.0), (1.0, 0.0)), ((0.0, 1.0), (1.0, 1.0))),
        )
        assert "when>" in mt.to_string()
        assert mt == MultiTrack(
            tracks=[
                Track(
                    track_items=[
                        TrackItem(
                            when=KmlDateTime(
                                dt=dt.datetime(
                                    2020,
                                    1,
                                    1,
                                    0,
                                    0,
                                    tzinfo=tzoffset(None, 0),
                                ),
                            ),
                            coord=geo.Point(0.0, 0.0),
                            angle=None,
                        ),
                        TrackItem(
                            when=KmlDateTime(
                                dt=dt.datetime(
                                    2020,
                                    1,
                                    1,
                                    0,
                                    10,
                                    tzinfo=tzoffset(None, 0),
                                ),
                            ),
                            coord=geo.Point(1.0, 0.0),
                            angle=None,
                        ),
                    ],
                ),
                Track(
                    track_items=[
                        TrackItem(
                            when=KmlDateTime(
                                dt=dt.datetime(
                                    2020,
                                    1,
                                    1,
                                    0,
                                    10,
                                    tzinfo=tzoffset(None, 0),
                                ),
                            ),
                            coord=geo.Point(0.0, 1.0),
                            angle=None,
                        ),
                        TrackItem(
                            when=KmlDateTime(
                                dt=dt.datetime(
                                    2020,
                                    1,
                                    1,
                                    0,
                                    20,
                                    tzinfo=tzoffset(None, 0),
                                ),
                            ),
                            coord=geo.Point(1.0, 1.0),
                            angle=None,
                        ),
                    ],
                ),
            ],
        )


def _track_doc(whens: list[str], coords: list[str], extra: str = "") -> str:
    elements = "".join(f"<kml:when>{when}</kml:when>" for when in whens)
    elements += "".join(f"<gx:coord>{coord}</gx:coord>" for coord in coords)
    return f"""
        <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
          xmlns:kml="http://www.opengis.net/kml/2.2">{elements}{extra}</gx:Track>
    """


def _years_and_coords(track: Track) -> list[tuple[int, PointType | None]]:
    years = [when.dt.year for when in track.whens]
    return list(zip(years, track.coords, strict=True))


class TestTrack(StdLibrary):
    """Test gx.Track."""

    def test_track_from_string_strips_whitespace_around_when(self) -> None:
        doc = _track_doc(["\n  2020-01-01T00:00:00Z\n  "], ["1 2 3"])

        track = Track.from_string(doc, ns="")

        assert _years_and_coords(track) == [(2020, (1.0, 2.0, 3.0))]

    def test_track_from_track_items(self) -> None:
        time1 = KmlDateTime(
            dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC),
        )
        angle = Angle()
        track_items = [TrackItem(when=time1, coord=geo.Point(1, 2), angle=angle)]

        track = Track(
            ns="",
            track_items=track_items,
        )

        assert "when>" in track.to_string()
        assert ">2023-01-01T00:00:00+00:00</" in track.to_string()
        assert "coord>" in track.to_string()
        assert ">1 2</" in track.to_string()
        assert "angles>" in track.to_string()
        assert ">0.0 0.0 0.0</" in track.to_string()
        assert "None" not in track.to_string()

    def test_track_from_whens_and_coords(self) -> None:
        whens = [
            KmlDateTime(
                dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC),
            ),
        ]
        coords = [(1, 2)]

        track = Track(
            whens=whens,
            coords=coords,
        )

        assert "when>" in track.to_string()
        assert ">2023-01-01T00:00:00+00:00</" in track.to_string()
        assert "coord>" in track.to_string()
        assert ">1 2</" in track.to_string()
        assert track.coords == ((1, 2),)

    def test_track_from_whens_and_coords_and_track_items(self) -> None:
        whens = [
            KmlDateTime(
                dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC),
            ),
        ]
        coords = [(1, 2)]
        time1 = KmlDateTime(
            dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC),
        )
        angle = Angle()
        track_items = [TrackItem(when=time1, coord=geo.Point(1, 2), angle=angle)]

        with pytest.raises(
            ValueError,
            match=r"^Cannot specify both track_items and whens, coords or angles$",
        ):
            Track(
                whens=whens,
                coords=coords,
                track_items=track_items,
            )

    def test_track_precision(self) -> None:
        track = Track(
            id="x",
            target_id="y",
            altitude_mode=None,
            track_items=[
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 9, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.207881, 37.371915, 156.0),
                    angle=Angle(heading=45.54676, tilt=66.2342, roll=77.0),
                ),
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 35, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.205712, 37.373288, 152.0),
                    angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                ),
            ],
        )

        xml = track.to_string(precision=2)
        assert "angles>45.55 66.23 77.00</" in xml
        assert "angles>1.00 2.00 3.00</" in xml
        assert "coord>-122.21 37.37 156.00</" in xml
        assert "coord>-122.21 37.37 152.00</" in xml

    def test_track_from_str(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-05-28T02:02:09Z</kml:when>
            <kml:when>2010-05-28T02:02:35Z</kml:when>
            <kml:when>2010-05-28T02:02:44Z</kml:when>
            <kml:when>2010-05-28T02:02:53Z</kml:when>
            <kml:when>2010-05-28T02:02:54Z</kml:when>
            <kml:when>2010-05-28T02:02:55Z</kml:when>
            <kml:when>2010-05-28T02:02:56Z</kml:when>
            <kml:when>2010-05-28T02:02:57Z</kml:when>
            <gx:angles>45.54676 66.2342 77.0</gx:angles>
            <gx:angles />
            <gx:angles>1 2 3</gx:angles>
            <gx:angles>1 2 3</gx:angles>
            <gx:angles>1 2 3</gx:angles>
            <gx:angles>1 2 3</gx:angles>
            <gx:angles>1 2 3</gx:angles>
            <gx:angles>1 2 3</gx:angles>
            <gx:coord>-122.207881 37.371915 156.000000</gx:coord>
            <gx:coord>-122.205712 37.373288 152.000000</gx:coord>
            <gx:coord>-122.204678 37.373939 147.000000</gx:coord>
            <gx:coord>-122.203572 37.374630 142.199997</gx:coord>
            <gx:coord>-112.203451 37.374690 141.800000</gx:coord>
            <gx:coord>-122.203451 37.374706 141.800003</gx:coord>
            <gx:coord>-122.203329 37.374780 141.199997</gx:coord>
            <gx:coord>-122.203207 37.374857 140.199997</gx:coord>
            </gx:Track>
        """
        expected_track = Track(
            ns="{http://www.google.com/kml/ext/2.2}",
            name_spaces={
                "kml": "{http://www.opengis.net/kml/2.2}",
                "atom": "{http://www.w3.org/2005/Atom}",
                "gx": "{http://www.google.com/kml/ext/2.2}",
            },
            id="",
            target_id="",
            altitude_mode=None,
            track_items=[
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 9, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.207881, 37.371915, 156.0),
                    angle=Angle(heading=45.54676, tilt=66.2342, roll=77.0),
                ),
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 35, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.205712, 37.373288, 152.0),
                    angle=None,
                ),
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 44, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.204678, 37.373939, 147.0),
                    angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                ),
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 53, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.203572, 37.37463, 142.199997),
                    angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                ),
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 54, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-112.203451, 37.37469, 141.8),
                    angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                ),
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 55, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.203451, 37.374706, 141.800003),
                    angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                ),
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 56, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.203329, 37.37478, 141.199997),
                    angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                ),
                TrackItem(
                    when=KmlDateTime(
                        dt=dt.datetime(2010, 5, 28, 2, 2, 57, tzinfo=tzutc()),
                    ),
                    coord=geo.Point(-122.203207, 37.374857, 140.199997),
                    angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                ),
            ],
        )

        track = Track.from_string(doc)

        assert track.geometry == geo.LineString(
            (
                (-122.207881, 37.371915, 156.0),
                (-122.205712, 37.373288, 152.0),
                (-122.204678, 37.373939, 147.0),
                (-122.203572, 37.37463, 142.199997),
                (-112.203451, 37.37469, 141.8),
                (-122.203451, 37.374706, 141.800003),
                (-122.203329, 37.37478, 141.199997),
                (-122.203207, 37.374857, 140.199997),
            ),
        )

        assert track.to_string() == expected_track.to_string()

    def test_track_from_str_invalid_when(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-02-32T02:02:09Z</kml:when>
            <gx:angles>45.54676 66.2342 77.0</gx:angles>
            <gx:coord>-122.207881 37.371915 156.000000</gx:coord>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert track.track_items == []

    def test_track_from_str_invalid_coord(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-02-14T02:02:09Z</kml:when>
            <gx:angles>45.54676 66.2342 77.0</gx:angles>
            <gx:coord>XYZ 37.371915 156.000000</gx:coord>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert track.track_items == []

    def test_track_from_str_too_many_angles(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-02-14T02:02:09Z</kml:when>
            <kml:when>2010-02-14T02:02:10Z</kml:when>
            <gx:angles>10 20 30 40</gx:angles>
            <gx:angles>1 2 3</gx:angles>
            <gx:coord>-122.207881 37.371915 156.000000</gx:coord>
            <gx:coord>-122.205712 37.373288 152.000000</gx:coord>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert track.angles == (None, (1.0, 2.0, 3.0))
        with pytest.raises(KMLParseError, match="expected: Angles"):
            Track.from_string(doc)

    @pytest.mark.parametrize(
        ("angles", "strict"),
        [
            ("<gx:angles/>", True),
            ("<gx:angles/>", False),
            ("<gx:angles>a b c</gx:angles>", False),
            ("<gx:angles>1,2,3</gx:angles>", False),
        ],
    )
    def test_track_from_str_angles_keep_position(
        self,
        angles: str,
        strict: bool,
    ) -> None:
        doc = f"""
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-02-14T02:02:09Z</kml:when>
            <kml:when>2010-02-14T02:02:10Z</kml:when>
            {angles}
            <gx:angles>1 2 3</gx:angles>
            <gx:coord>-122.207881 37.371915 156.000000</gx:coord>
            <gx:coord>-122.205712 37.373288 152.000000</gx:coord>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=strict)

        assert track.angles == (None, (1.0, 2.0, 3.0))

    def test_track_from_str_non_numeric_angles_strict(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2">
            <gx:angles>a b c</gx:angles>
            </gx:Track>
        """

        with pytest.raises(KMLParseError, match="expected: Angles"):
            Track.from_string(doc)

    @pytest.mark.parametrize(
        ("coord", "strict"),
        [
            ("<gx:coord>1</gx:coord>", False),
            ("<gx:coord>1 2 3 4</gx:coord>", False),
            ("<gx:coord>a b c</gx:coord>", False),
        ],
    )
    def test_track_from_str_unusable_coord(self, coord: str, strict: bool) -> None:
        doc = f"""
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-02-14T02:02:09Z</kml:when>
            <kml:when>2010-02-14T02:02:10Z</kml:when>
            <gx:angles>4 5 6</gx:angles>
            <gx:angles>1 2 3</gx:angles>
            {coord}
            <gx:coord>-122.205712 37.373288 152.000000</gx:coord>
            <kml:ExtendedData>
              <kml:SchemaData schemaUrl="#schema">
                <gx:SimpleArrayData name="heartrate">
                  <gx:value>100</gx:value>
                  <gx:value>101</gx:value>
                </gx:SimpleArrayData>
              </kml:SchemaData>
            </kml:ExtendedData>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=strict)

        assert track.coords == ((-122.205712, 37.373288, 152.0),)
        assert track.angles == ((1.0, 2.0, 3.0),)
        assert track.track_items[0].when == KmlDateTime(
            dt=dt.datetime(2010, 2, 14, 2, 2, 10, tzinfo=tzutc()),
        )
        assert track.extended_data
        schema_data = track.extended_data.elements[0]
        assert isinstance(schema_data, SchemaData)
        assert schema_data.array_data[0].data == ["101"]

    @pytest.mark.parametrize("value", ["1", "1 2 3 4"])
    def test_track_from_str_wrong_size_coord_strict(self, value: str) -> None:
        doc = f"""
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2">
            <gx:coord>{value}</gx:coord>
            </gx:Track>
        """

        with pytest.raises(KMLParseError, match="expected: Coordinates"):
            Track.from_string(doc)

    @pytest.mark.parametrize(
        ("position", "expected"),
        [
            (0, (None, (1.0, 2.0))),
            (1, ((1.0, 2.0), None)),
            (2, ((1.0, 2.0), (3.0, 4.0))),
        ],
    )
    def test_track_from_str_surplus_empty_coord(
        self,
        position: int,
        expected: tuple[tuple[float, float] | None, ...],
    ) -> None:
        """A spare empty coordinate counts, the positions are matched in order."""
        coords = ["<gx:coord>1 2</gx:coord>", "<gx:coord>3 4</gx:coord>"]
        coords.insert(position, "<gx:coord/>")
        doc = f"""
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-02-14T02:02:09Z</kml:when>
            <kml:when>2010-02-14T02:02:10Z</kml:when>
            {"".join(coords)}
            </gx:Track>
        """

        with pytest.raises(KMLParseError, match="equal numbers"):
            Track.from_string(doc)
        assert Track.from_string(doc, strict=False).coords == expected

    def test_track_from_str_nan_coord(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-02-14T02:02:09Z</kml:when>
            <gx:coord>nan nan nan</gx:coord>
            </gx:Track>
        """

        assert Track.from_string(doc, strict=False).track_items == []
        with pytest.raises(KMLParseError, match="expected: Coordinates"):
            Track.from_string(doc)

    def test_track_init_none_coord_keeps_array_data(self) -> None:
        array = SimpleArrayData(name="heartrate", data=["100", "101"])
        schema_data = SchemaData(schema_url="#schema", array_data=[array])
        extended_data = ExtendedData(elements=[schema_data])
        when = KmlDateTime(dt=dt.datetime(2010, 2, 14, tzinfo=tzutc()))

        track = Track(
            whens=[when, when],
            coords=[None, (1.0, 2.0)],
            extended_data=extended_data,
        )

        assert track.extended_data
        filtered = track.extended_data.elements[0]
        assert isinstance(filtered, SchemaData)
        assert filtered.array_data[0].data == ["100", "101"]
        assert array.data == ["100", "101"]

    def test_track_from_str_empty_when_and_coord(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when/>
            <kml:when>2010-02-14T02:02:10Z</kml:when>
            <gx:coord/>
            <gx:coord>1 2</gx:coord>
            <kml:ExtendedData>
              <kml:SchemaData schemaUrl="#schema">
                <gx:SimpleArrayData name="heartrate">
                  <gx:value>100</gx:value>
                  <gx:value>101</gx:value>
                </gx:SimpleArrayData>
              </kml:SchemaData>
            </kml:ExtendedData>
            </gx:Track>
        """

        with pytest.raises(KMLParseError, match="expected: DateTime"):
            Track.from_string(doc)
        track = Track.from_string(doc, strict=False)

        assert track.coords == ((1.0, 2.0),)
        assert track.extended_data
        schema_data = track.extended_data.elements[0]
        assert isinstance(schema_data, SchemaData)
        assert schema_data.array_data[0].data == ["101"]

    def test_track_from_str_surplus_empty_when(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when/>
            <kml:when>2010-02-14T02:02:10Z</kml:when>
            <gx:coord>1 2</gx:coord>
            </gx:Track>
        """

        with pytest.raises(KMLParseError, match="expected: DateTime"):
            Track.from_string(doc)
        assert Track.from_string(doc, strict=False).track_items == []

    def test_track_init_none_coord_keeps_other_extended_data(self) -> None:
        data = Data(name="holder", value="someone")
        array = SimpleArrayData(name="heartrate", data=["100"])
        schema_data = SchemaData(schema_url="#schema", array_data=[array])
        extended_data = ExtendedData(elements=[data, schema_data])
        when = KmlDateTime(dt=dt.datetime(2010, 2, 14, tzinfo=tzutc()))

        track = Track(
            whens=[when, when],
            coords=[None, (1.0, 2.0)],
            extended_data=extended_data,
        )

        assert track.extended_data
        kept_data, kept_schema_data = track.extended_data.elements
        assert kept_data is data
        assert isinstance(kept_schema_data, SchemaData)
        assert kept_schema_data.array_data[0].data == ["100"]

    @pytest.mark.parametrize("bad_when", ["2020--31", "2020--12"])
    def test_track_from_str_non_strict_keeps_pairs(self, bad_when: str) -> None:
        doc = f"""
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>{bad_when}</kml:when>
            <kml:when>2021</kml:when>
            <kml:when>2022</kml:when>
            <gx:coord>1 2 3</gx:coord>
            <gx:coord>4 5 6</gx:coord>
            <gx:coord>7 8 9</gx:coord>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert [when.dt.year for when in track.whens] == [2021, 2022]
        assert track.geometry == geo.LineString([(4, 5, 6), (7, 8, 9)])

    @pytest.mark.parametrize("bad_coord", ["1", "1 2 3 4"])
    def test_track_from_str_non_strict_skips_wrong_length_coord(
        self,
        bad_coord: str,
    ) -> None:
        doc = f"""
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2020</kml:when>
            <kml:when>2021</kml:when>
            <kml:when>2022</kml:when>
            <gx:coord>{bad_coord}</gx:coord>
            <gx:coord>4 5 6</gx:coord>
            <gx:coord>7 8</gx:coord>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert [when.dt.year for when in track.whens] == [2021, 2022]
        assert track.coords == ((4, 5, 6), (7, 8))

    def test_track_from_str_non_strict_filters_array_data(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2020</kml:when>
            <kml:when>2021</kml:when>
            <kml:when>2022</kml:when>
            <gx:coord>XYZ 2 3</gx:coord>
            <gx:coord>4 5 6</gx:coord>
            <gx:coord>7 8 9</gx:coord>
            <kml:ExtendedData><kml:SchemaData schemaUrl="#s">
            <gx:SimpleArrayData name="a">
            <gx:value>10</gx:value><gx:value>20</gx:value><gx:value>30</gx:value>
            </gx:SimpleArrayData>
            <gx:SimpleArrayData name="b">
            <gx:value>1</gx:value><gx:value>2</gx:value>
            </gx:SimpleArrayData>
            </kml:SchemaData></kml:ExtendedData>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert track.extended_data
        schema_data = track.extended_data.elements[0]
        assert isinstance(schema_data, SchemaData)
        arrays = schema_data.array_data
        assert [when.dt.year for when in track.whens] == [2021, 2022]
        assert arrays[0].data == ["20", "30"]
        assert arrays[1].data == ["1", "2"]

    def test_track_from_str_non_strict_filters_short_angles(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2020</kml:when>
            <kml:when>2021</kml:when>
            <kml:when>2022</kml:when>
            <gx:coord>XYZ 2 3</gx:coord>
            <gx:coord>4 5 6</gx:coord>
            <gx:coord>7 8 9</gx:coord>
            <gx:angles>10 0 0</gx:angles>
            <gx:angles>20 0 0</gx:angles>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert track.angles == ((20, 0, 0), None)

    def test_track_from_str_non_strict_keeps_short_angles(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2020</kml:when>
            <kml:when>2021</kml:when>
            <gx:coord>1 2 3</gx:coord>
            <gx:coord>4 5 6</gx:coord>
            <gx:angles>10 0 0</gx:angles>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=False)

        assert track.angles == ((10, 0, 0), None)

    def test_track_from_str_non_strict_in_kml(self) -> None:
        doc = """
            <kml:kml xmlns:kml="http://www.opengis.net/kml/2.2"
              xmlns:gx="http://www.google.com/kml/ext/2.2">
            <kml:Placemark><gx:Track>
            <kml:when>2020--31</kml:when>
            <kml:when>2021</kml:when>
            <gx:coord>1 2 3</gx:coord>
            <gx:coord>4 5 6</gx:coord>
            </gx:Track></kml:Placemark>
            </kml:kml>
        """

        kml = fastkml.KML.from_string(doc, strict=False)

        placemark = kml.features[0]
        assert isinstance(placemark, fastkml.Placemark)
        track = placemark.kml_geometry
        assert isinstance(track, Track)
        assert [when.dt.year for when in track.whens] == [2021]
        assert track.track_items[0].coord == geo.Point(4, 5, 6)

    @pytest.mark.parametrize("strict", [True, False])
    def test_track_from_str_ignores_foreign_namespace_elements(
        self,
        strict: bool,
    ) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2"
              xmlns:x="urn:example">
            <kml:when>2020</kml:when>
            <kml:when>2021</kml:when>
            <gx:coord>1 2 3</gx:coord>
            <gx:coord>4 5 6</gx:coord>
            <x:when>1999</x:when>
            <x:coord>9 9 9</x:coord>
            </gx:Track>
        """

        track = Track.from_string(doc, strict=strict)

        assert [when.dt.year for when in track.whens] == [2020, 2021]
        assert track.geometry == geo.LineString([(1, 2, 3), (4, 5, 6)])

    def test_track_from_str_strict_rejects_day_without_month(self) -> None:
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2020--31</kml:when>
            <gx:coord>1 2 3</gx:coord>
            </gx:Track>
        """

        with pytest.raises(KMLParseError, match="expected: DateTime"):
            Track.from_string(doc)

    @pytest.mark.parametrize(
        ("whens", "coords", "expected"),
        [
            (["bad"], ["1 1", "2 2"], []),
            (["bad", "bad"], ["1 1", "2 2", "3 3"], []),
            (["bad", "2021", "2022"], ["1 1", "2 2", "x"], [(2021, (2, 2))]),
            (
                ["bad", "2021", "2022"],
                ["1 1", "2 2", ""],
                [(2021, (2, 2)), (2022, None)],
            ),
            (
                ["9999-12-31T24:00:00", "2021"],
                ["1 1", "2 2"],
                [(2021, (2, 2))],
            ),
            (
                ["2020", "bad", "2022"],
                ["", "2 2", "3 3"],
                [(2020, None), (2022, (3, 3))],
            ),
            (["", "2021"], ["1 1", "2 2"], [(2021, (2, 2))]),
        ],
    )
    def test_track_from_str_unusable_positions(
        self,
        whens: list[str],
        coords: list[str],
        expected: list[tuple[int, tuple[float, float]]],
    ) -> None:
        doc = _track_doc(whens, coords)

        track = Track.from_string(doc, strict=False)

        assert _years_and_coords(track) == expected

    @pytest.mark.parametrize(
        ("whens", "coords"),
        [
            (["2020", "2021"], ["1 1"]),
            (["2020"], ["1 1", "2 2"]),
            (["2020", "2021"], []),
        ],
    )
    def test_track_from_str_unequal_counts_strict(
        self,
        whens: list[str],
        coords: list[str],
    ) -> None:
        doc = _track_doc(whens, coords)

        with pytest.raises(KMLParseError, match="equal numbers"):
            Track.from_string(doc)

    @pytest.mark.parametrize(
        ("whens", "coords", "expected"),
        [
            (["bad", "2021", "2022"], ["1 1", "2 2"], [(2021, (2, 2))]),
            (["2020", "2021"], ["1 1"], [(2020, (1, 1))]),
            (["2020"], ["1 1", "2 2"], [(2020, (1, 1))]),
            (["bad", "2021", ""], ["1 1", "2 2"], [(2021, (2, 2))]),
            (["2020", "2021"], [], []),
        ],
    )
    def test_track_from_str_unequal_counts(
        self,
        whens: list[str],
        coords: list[str],
        expected: list[tuple[int, tuple[float, float]]],
    ) -> None:
        doc = _track_doc(whens, coords)

        track = Track.from_string(doc, strict=False)

        assert _years_and_coords(track) == expected

    @pytest.mark.parametrize(
        ("whens", "coords", "expected"),
        [
            (["2001", "", "2003"], ["", "2 2"], [(2001, None)]),
            (["", "2002", "2003"], ["1 1", ""], [(2002, None)]),
        ],
    )
    def test_track_from_str_spare_empty_when(
        self,
        whens: list[str],
        coords: list[str],
        expected: list[tuple[int, tuple[float, float]]],
    ) -> None:
        doc = _track_doc(whens, coords)

        with pytest.raises(KMLParseError, match="expected: DateTime"):
            Track.from_string(doc)
        track = Track.from_string(doc, strict=False)

        assert _years_and_coords(track) == expected

    @pytest.mark.parametrize(
        "whens",
        [
            ["bad", "2021", ""],
            ["bad", "2021", "2022"],
        ],
    )
    def test_track_from_str_array_data_of_left_out_positions(
        self,
        whens: list[str],
    ) -> None:
        arrays = """
            <kml:ExtendedData><kml:SchemaData schemaUrl="#schema">
              <gx:SimpleArrayData name="per_when">
                <gx:value>100</gx:value>
                <gx:value>101</gx:value>
                <gx:value>102</gx:value>
              </gx:SimpleArrayData>
              <gx:SimpleArrayData name="per_coord">
                <gx:value>200</gx:value>
                <gx:value>201</gx:value>
              </gx:SimpleArrayData>
            </kml:SchemaData></kml:ExtendedData>
        """
        doc = _track_doc(whens, ["1 1", "2 2"], arrays)

        track = Track.from_string(doc, strict=False)

        assert track.extended_data
        schema_data = track.extended_data.elements[0]
        assert isinstance(schema_data, SchemaData)
        assert [array.data for array in schema_data.array_data] == [["101"], ["201"]]

    def test_track_init_surplus_none_coord(self) -> None:
        """A spare None counts, so the constructor is as strict as parsing."""
        when = KmlDateTime(dt=dt.datetime(2010, 2, 14, tzinfo=tzutc()))

        with pytest.raises(ValueError, match="Cannot match 1 whens to 2 coords"):
            Track(whens=[when], coords=[None, (1.0, 2.0)])

    def test_track_from_str_without_positions(self) -> None:
        track = Track.from_string(_track_doc([], []))

        assert track.track_items == []

    def test_track_from_str_blank_when_is_empty(self) -> None:
        doc = _track_doc(["  ", "2021"], ["1 1", "2 2"])

        with pytest.raises(KMLParseError, match="expected: DateTime"):
            Track.from_string(doc)
        track = Track.from_string(doc, strict=False)

        assert _years_and_coords(track) == [(2021, (2, 2))]

    @pytest.mark.parametrize(
        ("whens", "coords"),
        [
            (["2001", "2002", "2003"], ["1 1", "", "3 3", "4 4"]),
            (["2001"], ["1 1", ""]),
        ],
    )
    def test_track_from_str_spare_empty_coord_strict(
        self,
        whens: list[str],
        coords: list[str],
    ) -> None:
        with pytest.raises(KMLParseError, match="equal numbers of when and coord"):
            Track.from_string(_track_doc(whens, coords))

    def test_track_from_str_spare_empty_coord_does_not_move_positions(self) -> None:
        doc = _track_doc(["2001", "2002", "2003"], ["1 1", "", "3 3", "4 4"])

        track = Track.from_string(doc, strict=False)

        assert _years_and_coords(track) == [
            (2001, (1, 1)),
            (2002, None),
            (2003, (3, 3)),
        ]

    @pytest.mark.parametrize("count", [1, 3])
    def test_track_from_str_unequal_angles(self, count: int) -> None:
        angles = "<gx:angles>1 0 0</gx:angles>" * count
        doc = _track_doc(["2020", "2021"], ["1 1", "2 2"], angles)

        with pytest.raises(KMLParseError, match="equal numbers of when and angles"):
            Track.from_string(doc)
        assert len(Track.from_string(doc, strict=False).track_items) == 2

    def test_track_from_str_extended_data(self) -> None:
        doc = (
            '<gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2" xmlns:kml="http://www.opengis.net/kml/2.2">'
            "<when>2010-05-28T02:02:09Z</when>"
            "<when>2010-05-28T02:02:35Z</when>"
            "<when>2010-05-28T02:02:44Z</when>"
            "<when>2010-05-28T02:02:53Z</when>"
            "<when>2010-05-28T02:02:54Z</when>"
            "<when>2010-05-28T02:02:55Z</when>"
            "<when>2010-05-28T02:02:56Z</when>"
            "<gx:coord>-122.207881 37.371915 156.000000</gx:coord>"
            "<gx:coord>-122.205712 37.373288 152.000000</gx:coord>"
            "<gx:coord>-122.204678 37.373939 147.000000</gx:coord>"
            "<gx:coord>-122.203572 37.374630 142.199997</gx:coord>"
            "<gx:coord>-122.203451 37.374706 141.800003</gx:coord>"
            "<gx:coord>-122.203329 37.374780 141.199997</gx:coord>"
            "<gx:coord>-122.203207 37.374857 140.199997</gx:coord>"
            "<kml:ExtendedData>"
            '<kml:SchemaData schemaUrl="#schema">'
            '<gx:SimpleArrayData name="cadence">'
            "<gx:value>86</gx:value>"
            "<gx:value>103</gx:value>"
            "<gx:value>108</gx:value>"
            "<gx:value>113</gx:value>"
            "<gx:value>113</gx:value>"
            "<gx:value>113</gx:value>"
            "<gx:value>113</gx:value>"
            "</gx:SimpleArrayData>"
            '<gx:SimpleArrayData name="heartrate">'
            "<gx:value>181</gx:value>"
            "<gx:value>177</gx:value>"
            "<gx:value>175</gx:value>"
            "<gx:value>173</gx:value>"
            "<gx:value>173</gx:value>"
            "<gx:value>173</gx:value>"
            "<gx:value>173</gx:value>"
            "</gx:SimpleArrayData>"
            '<gx:SimpleArrayData name="power">'
            "<gx:value>327.0</gx:value>"
            "<gx:value>177.0</gx:value>"
            "<gx:value>179.0</gx:value>"
            "<gx:value>162.0</gx:value>"
            "<gx:value>166.0</gx:value>"
            "<gx:value>177.0</gx:value>"
            "<gx:value>183.0</gx:value>"
            "</gx:SimpleArrayData>"
            "</kml:SchemaData>"
            "</kml:ExtendedData>"
            "</gx:Track>"
        )
        expected_data = ExtendedData(
            elements=[
                SchemaData(
                    schema_url="#schema",
                    array_data=[
                        SimpleArrayData(
                            name="cadence",
                            data=["86", "103", "108", "113", "113", "113", "113"],
                        ),
                        SimpleArrayData(
                            name="heartrate",
                            data=["181", "177", "175", "173", "173", "173", "173"],
                        ),
                        SimpleArrayData(
                            name="power",
                            data=[
                                "327.0",
                                "177.0",
                                "179.0",
                                "162.0",
                                "166.0",
                                "177.0",
                                "183.0",
                            ],
                        ),
                    ],
                ),
            ],
        )
        track = Track.from_string(doc)
        assert track.extended_data == expected_data

    def test_track_missing_angle_keeps_position(self) -> None:
        """An angle stays with its position when the position before has none."""
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))
        track = Track(
            track_items=[
                TrackItem(when=when, coord=geo.Point(1, 2), angle=None),
                TrackItem(when=when, coord=geo.Point(3, 4), angle=Angle(5, 5, 5)),
            ],
        )

        parsed = Track.from_string(track.to_string())

        assert [item.angle for item in parsed.track_items] == [
            None,
            Angle(5, 5, 5),
        ]

    def test_track_without_angles_writes_no_angles(self) -> None:
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))
        track = Track(track_items=[TrackItem(when=when, coord=geo.Point(1, 2))])

        assert "angles" not in track.to_string()

    def test_track_item_without_coord_is_kept(self) -> None:
        """A position without a coordinate keeps its array values."""
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))
        item = TrackItem(when=when, coord=geo.Point(3, 4))
        no_coord = TrackItem(when=when, coord=None)

        track = Track(
            track_items=[no_coord, item],
            extended_data=_heartrate("100", "101"),
        )

        assert track.track_items == [no_coord, item]
        assert track.extended_data == _heartrate("100", "101")
        assert Track.from_string(track.to_string()).coords == (None, (3.0, 4.0))

    def test_track_item_without_coord_appended_later_is_written(self) -> None:
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))
        track = Track(
            track_items=[
                TrackItem(when=when, coord=geo.Point(1, 2), angle=Angle(5, 5, 5)),
            ],
        )
        track.track_items.append(TrackItem(when=when, coord=None))

        parsed = Track.from_string(track.to_string())

        assert parsed.coords == ((1.0, 2.0), None)
        assert parsed.angles == ((5.0, 5.0, 5.0), None)

    @pytest.mark.parametrize("count", [1, 3])
    def test_track_init_unequal_angles(self, count: int) -> None:
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))

        with pytest.raises(
            ValueError,
            match=rf"^Cannot match 2 whens to {count} angles$",
        ):
            Track(
                whens=[when, when],
                coords=[(1, 2), (3, 4)],
                angles=[(1, 0, 0)] * count,
            )

    def test_track_init_nan_coord_keeps_array_data(self) -> None:
        """A NaN coordinate is no coordinate, its position is kept."""
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))

        track = Track(
            whens=[when, when],
            coords=[(float("nan"), 1), (2, 2)],
            extended_data=_heartrate("100", "101"),
        )

        assert track.coords == (None, (2, 2))
        assert len(track.track_items) == 2
        assert track.extended_data == _heartrate("100", "101")

    def test_track_write_filters_array_data_of_appended_item(self) -> None:
        """Array values stay with their positions, the track is not modified."""
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))
        item = TrackItem(when=when, coord=geo.Point(1, 2))
        track = Track(track_items=[item], extended_data=_heartrate("100", "101"))
        track.track_items.insert(
            0,
            TrackItem(when=cast("KmlDateTime", None), coord=geo.Point(3, 4)),
        )

        parsed = Track.from_string(track.to_string())

        assert parsed.extended_data is not None
        assert "101" in parsed.extended_data.to_string()
        assert "100" not in parsed.extended_data.to_string()
        assert track.extended_data == _heartrate("100", "101")

    def test_track_item_without_when_is_left_out(self) -> None:
        """A position without a time would be written as the text None."""
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))
        item = TrackItem(when=when, coord=geo.Point(3, 4))
        no_when = TrackItem(when=cast("KmlDateTime", None), coord=geo.Point(1, 2))

        track = Track(
            track_items=[no_when, item],
            extended_data=_heartrate("100", "101"),
        )

        assert track.track_items == [item]
        assert track.extended_data == _heartrate("101")

    def test_track_item_without_when_appended_later_is_not_written(self) -> None:
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))
        item = TrackItem(when=when, coord=geo.Point(3, 4))
        track = Track(track_items=[item], extended_data=_heartrate("100", "101"))
        no_when = TrackItem(when=cast("KmlDateTime", None), coord=geo.Point(1, 2))
        track.track_items.insert(0, no_when)

        parsed = Track.from_string(track.to_string())

        assert parsed.whens == track.whens == (when,)
        assert parsed.coords == track.coords == ((3.0, 4.0),)
        assert track.geometry == geo.LineString([(3, 4)])
        assert parsed.extended_data is not None
        assert "100" not in parsed.extended_data.to_string()

    @pytest.mark.parametrize(("when_count", "coord_count"), [(1, 1), (2, 2)])
    def test_track_init_without_positions_drops_array_data(
        self,
        when_count: int,
        coord_count: int,
    ) -> None:
        values = [str(number) for number in range(coord_count)]

        track = Track(
            whens=[None] * when_count,
            coords=[None] * coord_count,
            extended_data=_heartrate(*values),
        )

        assert not track.track_items
        assert track.extended_data == _heartrate()

    @pytest.mark.parametrize(
        "coords",
        [[(float("nan"), 1), (2, 2)], [(2, 2), (float("nan"), 1)]],
    )
    def test_track_init_surplus_nan_coord(
        self,
        coords: list[tuple[float, int]],
    ) -> None:
        """A spare NaN coordinate counts, as a spare None does."""
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))

        with pytest.raises(ValueError, match="Cannot match 1 whens to 2 coords"):
            Track(whens=[when], coords=coords)

    def test_track_with_only_unusable_items_is_false(self) -> None:
        track = Track()
        track.track_items.append(
            TrackItem(when=cast("KmlDateTime", None), coord=geo.Point(1, 2)),
        )

        assert not track

    def test_track_from_whens_and_track_items(self) -> None:
        """
        A caller passing only timestamps along with track_items gets an error.

        Otherwise that data would be silently discarded.
        """
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))
        track_items = [TrackItem(when=when, coord=geo.Point(1, 2))]

        with pytest.raises(
            ValueError,
            match=r"^Cannot specify both track_items and whens, coords or angles$",
        ):
            Track(whens=[when], track_items=track_items)

    def test_track_from_unpaired_whens_and_coords(self) -> None:
        """
        Every track position needs a timestamp and a coordinate.

        Unequal lists are rejected, or a user's track is silently truncated.
        """
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))

        with pytest.raises(
            ValueError,
            match=r"^Cannot match 1 whens to 2 coords$",
        ):
            Track(whens=[when], coords=[(1, 2), (3, 4)])

    @pytest.mark.parametrize(
        ("when_count", "coord_count"),
        [(1, 0), (0, 1), (2, 1)],
    )
    def test_track_from_unmatched_whens_and_coords(
        self,
        when_count: int,
        coord_count: int,
    ) -> None:
        """A missing or short list is an error, or the data is silently dropped."""
        when = KmlDateTime(dt.datetime(2023, 1, 1, 0, 0, 0, tzinfo=dt.UTC))

        with pytest.raises(
            ValueError,
            match=rf"^Cannot match {when_count} whens to {coord_count} coords$",
        ):
            Track(
                whens=[when] * when_count or None,
                coords=[(1, 2)] * coord_count or None,
            )

    def test_track_keeps_namespace(self) -> None:
        """
        A caller's chosen namespace is used for the track.

        Otherwise it is written and looked up under the gx namespace instead.
        """
        track = Track(ns="")

        assert track.ns == ""

    def test_track_keeps_name_spaces(self) -> None:
        """
        A caller's custom namespace mappings are retained on the track.

        Otherwise its namespace lookups use only the library defaults.
        """
        track = Track(name_spaces={"foo": "{http://example.com/foo}"})

        assert track.name_spaces["foo"] == "{http://example.com/foo}"

    def test_track_keeps_id(self) -> None:
        """
        A track's id survives construction.

        Otherwise KML updates and references can no longer target it.
        """
        track = Track(id="track-1")

        assert track.id == "track-1"

    def test_track_keeps_altitude_mode(self) -> None:
        """
        The altitude mode of a track is kept.

        Otherwise viewers clamp the track to the ground and ignore its altitudes.
        """
        track = Track(altitude_mode=AltitudeMode.absolute)

        assert track.altitude_mode == AltitudeMode.absolute

    def test_track_keeps_additional_kwargs(self) -> None:
        """
        Extra attributes, such as those of registered extensions, are retained.

        Otherwise that data is silently lost.
        """
        track = Track(extension_value="kept")

        assert track.extension_value == "kept"

    def test_track_repr_round_trip(self) -> None:
        """
        The repr of a gx:Track can be evaluated to rebuild an equal object.

        A malformed repr breaks that reconstruction (docs/HISTORY.md).
        """
        track = Track()

        assert eval(repr(track), {}, {"fastkml": fastkml}) == track  # noqa: S307

    def test_track_from_str_unqualified_coord(self) -> None:
        """
        A gx:Track with coordinates lacking the gx namespace keeps its positions.

        Otherwise the reader silently loads an empty track.
        """
        doc = (
            '<gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2">'
            "<when>2020-01-01T00:00:00Z</when>"
            "<coord>1 2</coord>"
            "</gx:Track>"
        )

        track = Track.from_string(doc)

        assert track.coords == ((1.0, 2.0),)

    def test_track_writes_when_in_kml_namespace(self) -> None:
        """
        A gx:Track timestamp is written as a KML when element.

        Otherwise consumers such as Google Earth cannot place positions in time.
        """
        track = Track(
            whens=[KmlDateTime(dt.datetime(2023, 1, 1, tzinfo=dt.UTC))],
            coords=[(1, 2)],
        )

        element = track.etree_element()

        assert element.find(f"{track.name_spaces['kml']}when") is not None

    def test_track_from_str_invalid_coord_strict(self) -> None:
        """No business rule could be found for this behaviour."""
        doc = """
            <gx:Track xmlns:gx="http://www.google.com/kml/ext/2.2"
              xmlns:kml="http://www.opengis.net/kml/2.2">
            <kml:when>2010-02-14T02:02:09Z</kml:when>
            <gx:coord>XYZ 37.371915 156.000000</gx:coord>
            </gx:Track>
        """

        with pytest.raises(KMLParseError, match="expected: Coordinates"):
            Track.from_string(doc)


class TestMultiTrack(StdLibrary):
    """Test gx.MultiTrack."""

    def test_multitrack(self) -> None:
        track = MultiTrack(
            ns="",
            interpolate=True,
            tracks=[
                Track(
                    ns="",
                    track_items=[
                        TrackItem(
                            when=KmlDateTime(
                                dt.datetime(
                                    2010,
                                    5,
                                    28,
                                    2,
                                    2,
                                    55,
                                    tzinfo=tzutc(),
                                ),
                            ),
                            coord=geo.Point(0, 0),
                            angle=None,
                        ),
                        TrackItem(
                            when=KmlDateTime(
                                dt.datetime(
                                    2010,
                                    5,
                                    28,
                                    2,
                                    2,
                                    56,
                                    tzinfo=tzutc(),
                                ),
                            ),
                            coord=geo.Point(1, 1),
                            angle=None,
                        ),
                        TrackItem(
                            when=KmlDateTime(
                                dt.datetime(
                                    2010,
                                    5,
                                    28,
                                    2,
                                    2,
                                    57,
                                    tzinfo=tzutc(),
                                ),
                            ),
                            coord=geo.Point(1, 2),
                            angle=None,
                        ),
                        TrackItem(
                            when=KmlDateTime(
                                dt.datetime(
                                    2010,
                                    5,
                                    28,
                                    2,
                                    2,
                                    58,
                                    tzinfo=tzutc(),
                                ),
                            ),
                            coord=geo.Point(2, 2),
                            angle=None,
                        ),
                    ],
                ),
                Track(
                    ns="",
                    track_items=[
                        TrackItem(
                            when=KmlDateTime(
                                dt.datetime(
                                    2010,
                                    5,
                                    28,
                                    2,
                                    2,
                                    55,
                                    tzinfo=tzutc(),
                                ),
                            ),
                            coord=geo.Point(-122.203451, 37.374706, 141.800003),
                            angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                        ),
                        TrackItem(
                            when=KmlDateTime(
                                dt.datetime(
                                    2010,
                                    5,
                                    28,
                                    2,
                                    2,
                                    56,
                                    tzinfo=tzutc(),
                                ),
                            ),
                            coord=geo.Point(-122.203329, 37.37478, 141.199997),
                            angle=Angle(heading=1.0, tilt=2.0, roll=3.0),
                        ),
                    ],
                ),
            ],
        )

        assert track.geometry == geo.MultiLineString(
            (
                ((0, 0), (1, 1), (1, 2), (2, 2)),
                (
                    (-122.203451, 37.374706, 141.800003),
                    (-122.203329, 37.37478, 141.199997),
                ),
            ),
        )
        assert "MultiTrack>" in track.to_string()
        assert "interpolate>1</" in track.to_string()
        assert "Track>" in track.to_string()
        assert "coord>" in track.to_string()
        assert "angles>" in track.to_string()
        assert "when>" in track.to_string()

    def test_placemark_keeps_multitrack(self) -> None:
        """
        A Placemark writes its MultiTrack to KML.

        Otherwise users silently lose their recorded track data on export.
        """
        track = Track(
            ns="",
            track_items=[
                TrackItem(
                    when=KmlDateTime(dt.date(2010, 5, 28)),
                    coord=geo.Point(0, 0),
                ),
            ],
        )
        placemark = Placemark(ns="", kml_geometry=MultiTrack(ns="", tracks=[track]))

        assert "MultiTrack>" in placemark.to_string()

    def test_multitrack_keeps_explicit_namespace(self) -> None:
        """
        A namespace the caller sets on a gx:MultiTrack is used.

        Otherwise the element is written in a namespace the caller did not ask for.
        """
        ns = "{http://www.opengis.net/kml/2.2}"

        track = MultiTrack(ns=ns)

        assert track.ns == ns

    def test_multitrack_keeps_custom_name_spaces(self) -> None:
        """
        A user's custom namespace prefixes are retained on a gx:MultiTrack.

        Otherwise lookups of those prefixes on the object fail.
        """
        track = MultiTrack(name_spaces={"acme": "{http://example.com/acme}"})

        assert track.name_spaces["acme"] == "{http://example.com/acme}"

    def test_multitrack_keeps_id_and_target_id(self) -> None:
        """
        A gx:MultiTrack keeps its id and targetId.

        Otherwise Update and other elements lose the references used to find it.
        """
        track = MultiTrack(id="ride-1", target_id="ride-0")

        assert track.id == "ride-1"
        assert track.target_id == "ride-0"

    def test_multitrack_keeps_altitude_mode(self) -> None:
        """
        The altitudeMode of a gx:MultiTrack is kept.

        Otherwise Google Earth places the tracks at the wrong height.
        """
        track = MultiTrack(altitude_mode=AltitudeMode.absolute)

        assert track.altitude_mode == AltitudeMode.absolute

    def test_multitrack_interpolate_equality(self) -> None:
        """An omitted interpolate flag means false, but not true."""
        tracks = [
            Track(
                whens=[
                    KmlDateTime(dt.date(2020, 1, 1)),
                    KmlDateTime(dt.date(2020, 1, 2)),
                ],
                coords=[(0, 0), (1, 1)],
            ),
            Track(
                whens=[
                    KmlDateTime(dt.date(2020, 1, 4)),
                    KmlDateTime(dt.date(2020, 1, 5)),
                ],
                coords=[(2, 2), (3, 3)],
            ),
        ]
        unset = MultiTrack(tracks=tracks)
        disabled = MultiTrack(tracks=tracks, interpolate=False)
        enabled = MultiTrack(tracks=tracks, interpolate=True)

        assert len(unset.tracks) == 2
        assert unset == disabled
        assert disabled == unset
        assert unset != enabled
        assert enabled != unset
        assert disabled != enabled

    def test_multitrack_repr_round_trip(self) -> None:
        """
        A user printing a gx:MultiTrack gets a repr that rebuilds an equal object.

        A malformed repr cannot be evaluated.
        """
        track = MultiTrack(ns="", interpolate=True)

        new_track = eval(repr(track), {}, {"fastkml": fastkml})  # noqa: S307

        assert new_track == track

    def test_multitrack_keeps_extra_keyword_arguments(self) -> None:
        """No business rule could be found for this behaviour."""
        track = MultiTrack(custom_attribute="custom value")

        assert track.custom_attribute == "custom value"


class TestLxmlGetGxGeometry(Lxml, TestGetGxGeometry):
    """Test with lxml."""


class TestPyuppsalaGetGxGeometry(Pyuppsala, TestGetGxGeometry):
    """Test with pyuppsala."""


class TestLxmlTrack(Lxml, TestTrack):
    """Test with lxml."""


class TestPyuppsalaTrack(Pyuppsala, TestTrack):
    """Test with pyuppsala."""


class TestLxmlMultiTrack(Lxml, TestMultiTrack):
    """Test with lxml."""


class TestPyuppsalaMultiTrack(Pyuppsala, TestMultiTrack):
    """Test with pyuppsala."""
